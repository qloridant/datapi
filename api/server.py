import json
import os
import re
import secrets
import uuid
from urllib.parse import urlencode
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException, Header, Request, Depends, Response, Query
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from jsonschema import validate, ValidationError
from pydantic import BaseModel
from adapters.python_adapter import PythonAdapter
from adapters.catala_adapter import CatalaAdapter
from adapters.openfisca_adapter import OpenfiscaAdapter
from catalog.manifest_loader import enrich_with_pyproject_text, flatten_package_manifest, load_manifest
from catalog.registry_records import describe, load_registry_records
from catalog.jsonld_converter import manifest_to_jsonld
from user.fc_mapping import FCMappingEngine, get_fc_mapping_engine, extract_mappings
from user.fc_client import exchange_code, fetch_userinfo
from user.apipart_client import fetch_quotient_familial, APIPartClientError
from user.dn_prefill_client import create_prefilled_dossier, DemarchePrefillError

AUTH_TOKEN = os.getenv("AUTH_TOKEN", "test-token")

app = FastAPI(title="Datapi POC")

# Origins allowed to call the public routes from a browser, comma-separated
CORS_ORIGINS = [origin for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin]
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
app.mount("/admin", StaticFiles(directory=STATIC_DIR, html=True), name="admin")
app.mount("/static", StaticFiles(directory=STATIC_DIR, html=True), name="static")

# The site that `mise run front:generate` writes: the catalogue of the registry and the user pages
FRONT_DIR = os.getenv("FRONT_DIR", os.path.join(os.path.dirname(__file__), "..", "front", ".output", "public"))

# Adapter registry: dispatch execution based on manifest.runtime.language.
ADAPTERS = {
    "python": PythonAdapter,
    "catala": CatalaAdapter,
    "openfisca": OpenfiscaAdapter,
}

# Simple in-memory manifest store for POC (replace with Postgres for prod)
MANIFEST_STORE = {}

# Records of algos.data.gouv.fr, which describe the algorithms whose manifest names a `record`
try:
    REGISTRY_RECORDS = load_registry_records()
except OSError:
    REGISTRY_RECORDS = {}

# ============================================================================
# FRANCE CONNECT INTEGRATION
# ============================================================================

# In-memory stores for POC (replace with database for production)
FC_SESSION_STORE: Dict[str, Dict[str, Any]] = {}  # session_id -> session_data
FC_USER_STORE: Dict[str, Dict[str, Any]] = {}  # user_id (sub) -> user_data + consent

FC_CONFIG = {
    "authorization_url": os.getenv(
        "FC_AUTHORIZATION_URL",
        "https://fcp-low.sbx.dev-franceconnect.fr/api/v2/authorize"
    ),
    "token_url": os.getenv(
        "FC_TOKEN_URL",
        "https://fcp-low.sbx.dev-franceconnect.fr/api/v2/token"
    ),
    "userinfo_url": os.getenv(
        "FC_USERINFO_URL",
        "https://fcp-low.sbx.dev-franceconnect.fr/api/v2/userinfo"
    ),
    "client_id": os.getenv("FRANCECONNECT_CLIENT_ID", ""),
    "client_secret": os.getenv("FRANCECONNECT_CLIENT_SECRET", ""),
    "redirect_uri": os.getenv(
        "FC_REDIRECT_URI",
        "http://localhost:8000/user/auth/fc/callback"
    ),
    # Scopes valides en mode intégration FC : scopes individuels uniquement
    # (les scopes agrégés "profile", "address", "phone" ne sont pas proposés
    # par FranceConnect, cf. docs partenaires FC "Accès aux données à l'aide
    # des scopes").
    "scopes": ["openid", "given_name", "family_name", "gender", "birthdate", "email"],
}

APIPART_CONFIG = {
    "base_url": os.getenv(
        "API_PARTICULIER_BASE_URL",
        "https://staging.particulier.api.gouv.fr"
    ),
    # SIRET du "client final" (exemples de la doc : DINUM en staging)
    "recipient": os.getenv("API_PARTICULIER_RECIPIENT", "13002526500013"),
}

DEMARCHE_NUMERIQUE_CONFIG = {
    "base_url": os.getenv(
        "DEMARCHE_NUMERIQUE_BASE_URL",
        "https://demarche.numerique.gouv.fr"
    ),
}

# Session configuration
SESSION_CONFIG = {
    "cookie_name": "datapi_fc_session",
    "cookie_max_age": 3600,  # 1 hour
    "cookie_secure": os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true",
    "cookie_httponly": True,
}

# Get FC mapping engine instance
fc_mapping_engine = get_fc_mapping_engine()


class FCSessionData(BaseModel):
    """France Connect session data."""
    session_id: str
    user_id: str  # FC sub claim
    access_token: str
    id_token: str
    claims: Dict[str, Any]
    created_at: datetime
    expires_at: datetime
    consent: Dict[str, bool]  # Field path -> consent boolean


class UserConsent(BaseModel):
    """User consent for data sharing with algorithms."""
    algorithm_id: str
    consented_fields: List[str]  # List of field paths user has consented to
    consented_at: datetime
    

class UserPivotData(BaseModel):
    """Pivot data for a user (extracted from FC claims)."""
    user_id: str
    given_name: Optional[str] = None
    family_name: Optional[str] = None
    full_name: Optional[str] = None
    birthdate: Optional[str] = None
    age: Optional[int] = None
    email: Optional[str] = None
    postal_code: Optional[str] = None
    department: Optional[str] = None
    city: Optional[str] = None
    identity_provider: Optional[str] = None
    
    @classmethod
    def from_fc_claims(cls, user_id: str, claims: Dict[str, Any]) -> "UserPivotData":
        """Create pivot data from FC claims using the mapping engine."""
        pivot_data = fc_mapping_engine.extract_pivot_data(claims)
        return cls(
            user_id=user_id,
            given_name=pivot_data.get("given_name"),
            family_name=pivot_data.get("family_name"),
            full_name=pivot_data.get("full_name"),
            birthdate=pivot_data.get("birthdate"),
            age=pivot_data.get("age"),
            email=pivot_data.get("email"),
            postal_code=pivot_data.get("postal_code"),
            department=pivot_data.get("department"),
            city=pivot_data.get("city"),
            identity_provider=pivot_data.get("identity_provider")
        )


def generate_session_id() -> str:
    """Generate a secure session ID."""
    return secrets.token_urlsafe(32)


def generate_state() -> str:
    """Generate a CSRF state token."""
    return secrets.token_urlsafe(16)


def get_session_from_cookie(request: Request) -> Optional[Dict[str, Any]]:
    """Get FC session from request cookie."""
    session_id = request.cookies.get(SESSION_CONFIG["cookie_name"])
    if not session_id:
        return None
    return FC_SESSION_STORE.get(session_id)


def get_user_from_session(session: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Get user data from session."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    return FC_USER_STORE.get(user_id)


def extract_apipart_provider(payload: Any) -> Optional[str]:
    """
    Extract the data provider name (e.g. "CNAF") from an API Particulier
    payload: v3 responses carry a "fournisseur" key inside their data block.
    """
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key == "fournisseur" and isinstance(value, str) and value:
                return value
            found = extract_apipart_provider(value)
            if found:
                return found
    elif isinstance(payload, list):
        for item in payload:
            found = extract_apipart_provider(item)
            if found:
                return found
    return None


def require_user_session(request: Request) -> Dict[str, Any]:
    """Dependency to require a valid user session."""
    session = get_session_from_cookie(request)
    if not session:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated. Please log in via France Connect."
        )
    
    # Check if session is expired
    expires_at = session.get("expires_at")
    if expires_at and datetime.fromisoformat(expires_at) < datetime.now():
        raise HTTPException(
            status_code=401,
            detail="Session expired. Please log in again."
        )
    
    return session

def require_auth(authorization: str | None = Header(default=None)):
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    token = authorization.split(" ", 1)[1]
    if token != AUTH_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid token")
    return token

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/manifest-schema")
def manifest_schema():
    # served for the /admin console's client-side manifest validation helper
    schema_path = os.path.join(os.path.dirname(__file__), "..", "catalog", "manifest.schema.json")
    with open(schema_path) as f:
        return json.load(f)

@app.post("/catalog/infer-schema")
def infer_schema(entrypoint: dict, token: str = Depends(require_auth)):
    # helper for the /admin console: generate input_schema/output_schema from the
    # compiled Catala module's own type hints, or from the variables of an OpenFisca system.
    if entrypoint.get("type") == "openfisca:variables":
        try:
            return OpenfiscaAdapter().infer_manifest_schemas(entrypoint)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
    if entrypoint.get("type") != "catala:scope":
        raise HTTPException(status_code=400, detail="schema inference only supported for entrypoint.type 'catala:scope' or 'openfisca:variables'")
    target = entrypoint.get("target")
    if not target:
        raise HTTPException(status_code=400, detail="entrypoint.target required")
    try:
        return CatalaAdapter().infer_manifest_schemas(target)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/catalog/enrich-from-pyproject")
def enrich_from_pyproject(body: dict, token: str = Depends(require_auth)):
    # helper for the /admin console: fill manifest.name/version/description/license/tags
    # from a pyproject.toml's [project] table, mirroring catalog.manifest_loader.load_manifest
    # for the manual-paste flow where there's no manifest.json file path to look next to.
    manifest = body.get("manifest")
    pyproject_toml = body.get("pyproject_toml")
    if not isinstance(manifest, dict):
        raise HTTPException(status_code=400, detail="body.manifest (object) required")
    if not isinstance(pyproject_toml, str) or not pyproject_toml.strip():
        raise HTTPException(status_code=400, detail="body.pyproject_toml (non-empty string) required")
    try:
        return enrich_with_pyproject_text(manifest, pyproject_toml)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"invalid pyproject.toml: {e}")

def store_manifest(manifest: dict) -> dict:
    if "algorithms" in manifest:
        entries = flatten_package_manifest(manifest)
        ids = []
        for entry in entries:
            if "id" not in entry:
                raise HTTPException(status_code=400, detail="each algorithms[] entry requires id")
            MANIFEST_STORE[entry["id"]] = entry
            ids.append(entry["id"])
        return {"status": "registered", "ids": ids}
    if "id" not in manifest:
        raise HTTPException(status_code=400, detail="manifest.id required")
    MANIFEST_STORE[manifest["id"]] = manifest
    return {"status": "registered", "id": manifest["id"]}

@app.post("/catalog/register")
def register_manifest(manifest: dict, token: str = Depends(require_auth)):
    return store_manifest(manifest)

# Manifests registered at startup, listed by path in PRELOAD_MANIFESTS and separated by commas
for manifest_path in filter(None, os.getenv("PRELOAD_MANIFESTS", "").split(",")):
    store_manifest(load_manifest(manifest_path.strip()))

@app.get("/catalog/{manifest_id}")
def get_manifest(manifest_id: str, token: str = Depends(require_auth)):
    m = MANIFEST_STORE.get(manifest_id)
    if not m:
        raise HTTPException(status_code=404, detail="manifest not found")
    return m

@app.get("/catalog/{manifest_id}/metadata.jsonld")
def manifest_metadata_jsonld(manifest_id: str, token: str = Depends(require_auth)):
    # generates a single-service metadata.jsonld from the already-flattened
    # stored entry -- reconstructing the original package's multi-service
    # grouping at export time is future work, out of scope here.
    m = MANIFEST_STORE.get(manifest_id)
    if not m:
        raise HTTPException(status_code=404, detail="manifest not found")
    return manifest_to_jsonld(m)

# List manifest ids in the store
@app.get("/catalog")
def get_manifest(token: str = Depends(require_auth)):
    return list(MANIFEST_STORE.keys())

# lightweight input validation + execution dispatch
@app.post("/execute/{manifest_id}")
async def execute(manifest_id: str, request: Request, token: str = Depends(require_auth)):
    manifest = MANIFEST_STORE.get(manifest_id)
    if not manifest:
        raise HTTPException(status_code=404, detail="manifest not found")
    return run_algorithm(manifest, await request.json())


def get_public_manifest(manifest_id: str) -> Dict[str, Any]:
    manifest = MANIFEST_STORE.get(manifest_id)
    if not manifest or not manifest.get("public"):
        raise HTTPException(status_code=404, detail="algorithm not found")
    return manifest


@app.get("/public/catalog/{manifest_id}")
def get_public_algorithm(manifest_id: str):
    manifest = get_public_manifest(manifest_id)
    return {
        "id": manifest_id,
        "record": manifest.get("record"),
        **describe(manifest, REGISTRY_RECORDS),
        "input_schema": manifest["input_schema"],
        "output_schema": manifest.get("output_schema", {}),
    }


@app.post("/public/execute/{manifest_id}")
async def execute_public(manifest_id: str, request: Request):
    return run_algorithm(get_public_manifest(manifest_id), await request.json())


def run_algorithm(manifest: Dict[str, Any], body: Any) -> JSONResponse:
    # validate input_schema
    try:
        validate(instance=body, schema=manifest["input_schema"])
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=f"input validation error: {e.message}")
    resources = manifest.get("resources", {})
    timeout = resources.get("timeout_seconds", 30)
    run_id = str(uuid.uuid4())
    language = manifest.get("runtime", {}).get("language")
    adapter_cls = ADAPTERS.get(language)
    if adapter_cls is None:
        raise HTTPException(status_code=400, detail=f"unsupported runtime.language '{language}'")
    result = adapter_cls().execute_sync(manifest, run_id, body, exec_opts={"timeout_seconds": timeout})
    return JSONResponse(status_code=200, content=result)


# ============================================================================
# FRANCE CONNECT AUTHENTICATION ENDPOINTS
# ============================================================================

@app.get("/user/auth/fc/login")
def fc_login(request: Request):
    """
    Initiate France Connect login flow.
    Redirects the user to France Connect authorization endpoint.
    """
    # Generate state token for CSRF protection
    state = generate_state()
    
    # Build authorization URL
    auth_url = FC_CONFIG["authorization_url"]
    params = {
        "client_id": FC_CONFIG["client_id"],
        "redirect_uri": FC_CONFIG["redirect_uri"],
        "scope": " ".join(FC_CONFIG["scopes"]),
        "response_type": "code",
        "state": state,
        "nonce": generate_state(),  # For replay protection
        "acr_values": "eidas1",  # Level of assurance
    }
    
    query_string = urlencode(params)
    return RedirectResponse(url=f"{auth_url}?{query_string}")


@app.get("/user/auth/fc/callback")
async def fc_callback(
    request: Request,
    code: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    error: Optional[str] = Query(None),
    error_description: Optional[str] = Query(None)
):
    """
    France Connect callback endpoint.
    Exchanges the authorization code for an access token and retrieves user info.
    """
    if error:
        return JSONResponse(
            status_code=400,
            content={"error": error, "error_description": error_description}
        )
    if code is None or state is None:
        return JSONResponse(
            status_code=400,
            content={"error": "invalid_callback", "error_description": "missing 'code' or 'state' parameter"}
        )
    
    # TODO: Validate state token (CSRF protection) - for POC, we skip
    
    # Exchange code for token
    try:
        token_data = await exchange_code(FC_CONFIG, code)
        claims = await fetch_userinfo(FC_CONFIG, token_data["access_token"])
        
        # Create session
        session_id = generate_session_id()
        now = datetime.now()
        expires_at = now + timedelta(seconds=SESSION_CONFIG["cookie_max_age"])

        # Sauvegarder le token
        session_data = {
            "session_id": session_id,
            "user_id": claims["sub"],
            "access_token": token_data,
            "id_token": f"mock_id_token_{secrets.token_hex(16)}",
            "claims": claims,
            "created_at": now.isoformat(),
            "expires_at": expires_at.isoformat(),
            "consent": {}  # Empty consent initially
        }
        
        # Store session
        FC_SESSION_STORE[session_id] = session_data
        
        # Create/Update user in store
        user_data = {
            "user_id": claims["sub"],
            "created_at": now.isoformat(),
            "last_login": now.isoformat(),
            "fc_claims": claims,
            "consent": {}  # Will be populated as user consents to algorithms
        }
        FC_USER_STORE[claims["sub"]] = user_data
        
        # Set cookie
        response = RedirectResponse(url="/user/algorithms")
        response.set_cookie(
            key=SESSION_CONFIG["cookie_name"],
            value=session_id,
            max_age=SESSION_CONFIG["cookie_max_age"],
            httponly=SESSION_CONFIG["cookie_httponly"],
            secure=SESSION_CONFIG["cookie_secure"],
            samesite="lax"
        )

        # Surcharge POC : en staging, un faux jeton FranceConnect déclenche la
        # fixture QF (identité "Georges CNAF") — cf. datagouv/apistration,
        # mocks/payloads/france_connect/cnaf_qfv2.yml. En flux réel (ou avec
        # un vrai jeton FC sandbox portant les scopes cnaf_*), utiliser
        # token_data["access_token"] à la place.
        fc_access_token_apipart = "cnaf_qfv2"
        try:
            session_data["apiparticulier"] = await fetch_quotient_familial(
                APIPART_CONFIG, fc_access_token_apipart
            )
        except APIPartClientError as e:
            print(f"API Particulier fetch failed: {e}")
            session_data["apiparticulier"] = None
        return response
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"France Connect authentication failed: {str(e)}"
        )


@app.get("/user/logout")
def logout(response: Response, request: Request):
    """Logout and clear session."""
    session_id = request.cookies.get(SESSION_CONFIG["cookie_name"])
    if session_id and session_id in FC_SESSION_STORE:
        del FC_SESSION_STORE[session_id]
    
    # Clear cookie
    response.delete_cookie(SESSION_CONFIG["cookie_name"])
    return RedirectResponse(url="/user/login")


# ============================================================================
# USER DATA ENDPOINTS
# ============================================================================

@app.get("/user/pivot")
def get_user_pivot(session: Dict[str, Any] = Depends(require_user_session)):
    """
    Get the pivot data for the current user.
    Pivot data are the core attributes extracted from FC claims.
    """
    claims = session.get("claims", {})
    pivot_data = fc_mapping_engine.extract_pivot_data(claims)
    return {
        "status": "ok",
        "pivot_data": pivot_data
    }


@app.get("/user/apiparticulier")
def get_user_apiparticulier(session: Dict[str, Any] = Depends(require_user_session)):
    """
    Get the API Particulier data for the current user.
    Fetched at FC login (France Connect modality) and stored in the session.
    """
    return {
        "status": "ok",
        "apiparticulier": session.get("apiparticulier")
    }


@app.get("/user/catalog")
def get_user_catalog(session: Dict[str, Any] = Depends(require_user_session)):
    """
    List all published algorithms in the catalog.
    For user interface, we return manifests with their FC mapping info.
    """
    manifest_ids = list(MANIFEST_STORE.keys())
    
    # Get user's consent for each algorithm
    user_id = session.get("user_id")
    user_data = FC_USER_STORE.get(user_id, {})
    user_consent = user_data.get("consent", {})
    
    catalog = []
    for manifest_id in manifest_ids:
        manifest = MANIFEST_STORE[manifest_id]
        
        # Check if algorithm has FC mapping (declared on input_schema properties)
        has_fc_mapping = bool(extract_mappings(manifest.get("input_schema", {})))
        
        # Check user consent for this algorithm
        algo_consent = user_consent.get(manifest_id, {})
        
        catalog.append({
            "id": manifest_id,
            **describe(manifest, REGISTRY_RECORDS),
            "tags": manifest.get("tags", []),
            "has_fc_mapping": has_fc_mapping,
            "consent_given": bool(algo_consent)
        })
    
    return {
        "status": "ok",
        "algorithms": catalog
    }


@app.get("/user/catalog/{manifest_id}")
def get_user_manifest(
    manifest_id: str,
    session: Dict[str, Any] = Depends(require_user_session)
):
    """
    Get a specific manifest with FC mapping information for the user.
    """
    manifest = MANIFEST_STORE.get(manifest_id)
    if not manifest:
        raise HTTPException(status_code=404, detail="Algorithm not found")
    
    # Merged user data: FC claims + API Particulier payload. The mapping
    # engine resolves "franceconnect" mappings against the claims and
    # "apiparticulier" mappings against the "apiparticulier" entry.
    claims = {
        **session.get("claims", {}),
        "apiparticulier": session.get("apiparticulier"),
    }
    
    # Check user consent for this algorithm
    user_id = session.get("user_id")
    user_data = FC_USER_STORE.get(user_id, {})
    user_consent = user_data.get("consent", {}).get(manifest_id, {})
    
    # Get field metadata using the mapping engine
    field_metadata = fc_mapping_engine.get_field_metadata(claims, manifest, user_consent)
    
    # Label API Particulier-mapped fields with the data provider (e.g. CNAF)
    apipart_provider = extract_apipart_provider(session.get("apiparticulier"))
    if apipart_provider:
        for field in field_metadata:
            if field.get("source") == "apiparticulier":
                field["provider"] = apipart_provider
    
    # Add consent status to each field
    for field in field_metadata:
        field_path = field["path"]
        field["consented"] = user_consent.get(field_path, False)
    
    summary = describe(manifest, REGISTRY_RECORDS)
    return {
        "status": "ok",
        "title": summary["title"],
        "description": summary["description"],
        "manifest": manifest,
        "field_metadata": field_metadata,
        "consent": user_consent
    }


@app.post("/user/consent")
async def update_user_consent(
    request: Request,
    session: Dict[str, Any] = Depends(require_user_session)
):
    """
    Update user consent for algorithm fields.
    Called when user accepts/rejects sharing specific FC data with an algorithm.
    """
    body = await request.json()
    
    algorithm_id = body.get("algorithm_id")
    if not algorithm_id:
        raise HTTPException(status_code=400, detail="algorithm_id required")
    
    consent_updates = body.get("consent", {})
    if not isinstance(consent_updates, dict):
        raise HTTPException(status_code=400, detail="consent must be an object")
    
    # Get user data
    user_id = session.get("user_id")
    user_data = FC_USER_STORE.get(user_id, {})
    
    # Initialize consent for this user if not exists
    if "consent" not in user_data:
        user_data["consent"] = {}
    
    # Initialize consent for this algorithm if not exists
    if algorithm_id not in user_data["consent"]:
        user_data["consent"][algorithm_id] = {}
    
    # Update consent for each field
    for field_path, consent_value in consent_updates.items():
        if isinstance(consent_value, bool):
            user_data["consent"][algorithm_id][field_path] = consent_value
    
    # Update session consent as well
    if "consent" not in session:
        session["consent"] = {}
    session["consent"][algorithm_id] = user_data["consent"][algorithm_id]
    
    return {
        "status": "ok",
        "consent": user_data["consent"][algorithm_id]
    }


@app.post("/user/execute/{manifest_id}")
async def user_execute(
    manifest_id: str,
    request: Request,
    session: Dict[str, Any] = Depends(require_user_session)
):
    """
    Execute an algorithm with user data (FC + manual inputs).
    
    This endpoint:
    1. Gets the manifest
    2. Applies FC mapping to pre-fill data
    3. Merges with user-provided data
    4. Validates against input_schema
    5. Executes the algorithm
    """
    manifest = MANIFEST_STORE.get(manifest_id)
    if not manifest:
        raise HTTPException(status_code=404, detail="Algorithm not found")
    
    # Merged user data: FC claims + API Particulier payload. The mapping
    # engine resolves "franceconnect" mappings against the claims and
    # "apiparticulier" mappings against the "apiparticulier" entry.
    claims = {
        **session.get("claims", {}),
        "apiparticulier": session.get("apiparticulier"),
    }
    
    # Get user consent for this algorithm
    user_id = session.get("user_id")
    user_data = FC_USER_STORE.get(user_id, {})
    user_consent = user_data.get("consent", {}).get(manifest_id, {})
    
    # Get user-provided input data from request
    body = await request.json()
    user_input = body.get("input", {})
    
    # Generate base payload from FC data
    input_payload, missing_fields, consent_fields = fc_mapping_engine.generate_input_payload(
        claims, manifest, user_consent
    )
    
    # Merge with user-provided data
    # A value recovered from France Connect or API Particulier takes precedence
    # over the one the browser sends: the user does not edit recovered data.
    def deep_merge(base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries, with override taking precedence."""
        result = dict(base)
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = deep_merge(result[key], value)
            else:
                result[key] = value
        return result
    
    final_input = deep_merge(user_input, input_payload)
    
    # Validate against input schema
    try:
        validate(instance=final_input, schema=manifest["input_schema"])
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=f"Input validation error: {e.message}")
    
    # Execute the algorithm
    resources = manifest.get("resources", {})
    timeout = resources.get("timeout_seconds", 30)
    run_id = str(uuid.uuid4())
    language = manifest.get("runtime", {}).get("language")
    adapter_cls = ADAPTERS.get(language)
    
    if adapter_cls is None:
        raise HTTPException(status_code=400, detail=f"Unsupported runtime.language '{language}'")
    
    # Log execution with user context
    execution_context = {
        "run_id": run_id,
        "manifest_id": manifest_id,
        "user_id": user_id,
        "timestamp": datetime.now().isoformat(),
        "input": final_input
    }
    
    result = adapter_cls().execute_sync(
        manifest, 
        run_id, 
        final_input, 
        exec_opts={"timeout_seconds": timeout}
    )
    
    # Add execution context to result
    result["execution_context"] = execution_context
    
    return JSONResponse(status_code=200, content=result)


# ============================================================================
# DEMARCHE NUMERIQUE PREFILL PROXY
# ============================================================================

# Clé de pré-remplissage DS : « champ_ » + identifiant base 64 du champ
# (stable, visible sur la page /preremplir/<slug> de la démarche).
_PREFILL_CHAMP_KEY_RE = re.compile(r"^champ_[A-Za-z0-9+/=]{1,64}$")
_MAX_PREFILL_FIELDS = 50
_MAX_PREFILL_VALUE_LEN = 200


def _validate_prefill_payload(body: Any) -> tuple:
    """Validate the demarche id and prefill body sent by the front-end.

    Keeps the proxy bounded: numeric demarche id, ``champ_<base64>`` keys,
    scalar values only.
    """
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Invalid prefill payload")
    demarche_id = body.get("demarche_id")
    prefill_body = body.get("prefill_body")
    if not isinstance(demarche_id, str) or not demarche_id.isdigit():
        raise HTTPException(status_code=400, detail="demarche_id must be a numeric string")
    if not isinstance(prefill_body, dict) or not (1 <= len(prefill_body) <= _MAX_PREFILL_FIELDS):
        raise HTTPException(status_code=400, detail=f"prefill_body must be an object of 1 to {_MAX_PREFILL_FIELDS} fields")
    for key, value in prefill_body.items():
        if not isinstance(key, str) or not _PREFILL_CHAMP_KEY_RE.match(key):
            raise HTTPException(status_code=400, detail=f"Invalid prefill key: {key}")
        if not isinstance(value, (str, bool, int, float)):
            raise HTTPException(status_code=400, detail=f"Invalid prefill value for key: {key}")
        if isinstance(value, str) and len(value) > _MAX_PREFILL_VALUE_LEN:
            raise HTTPException(status_code=400, detail=f"Prefill value too long for key: {key}")
    return demarche_id, prefill_body


@app.post("/user/demarche-prefill")
async def user_demarche_prefill(
    request: Request,
    session: Dict[str, Any] = Depends(require_user_session)
):
    """
    Create a pre-filled draft dossier on demarche.numerique.gouv.fr.

    Server-side proxy for the DS public prefill API, called by the front-end
    when the user clicks the action card: a dossier is created on click only
    (not on every algorithm execution), personal data stays out of URLs and
    browser calls, and no CORS dependency.
    """
    body = await request.json()
    demarche_id, prefill_body = _validate_prefill_payload(body)

    try:
        result = await create_prefilled_dossier(
            DEMARCHE_NUMERIQUE_CONFIG, demarche_id, prefill_body
        )
    except DemarchePrefillError as e:
        raise HTTPException(status_code=502, detail=str(e))

    dossier_url = result.get("dossier_url")
    if not dossier_url:
        raise HTTPException(status_code=502, detail="Prefill response missing dossier_url")
    return JSONResponse(status_code=200, content={
        "dossier_url": dossier_url,
        "dossier_number": result.get("dossier_number"),
    })


# ============================================================================
# USER PAGES AND SITE OF THE FRONT
# ============================================================================

def front_page() -> FileResponse:
    """The page of the generated front that renders a user route in the browser.

    The session protects the data routes: a page without session reads a 401
    from them and goes to the login page.
    """
    page = os.path.join(FRONT_DIR, "200.html")
    if not os.path.isfile(page):
        raise HTTPException(status_code=503, detail="The front is not generated: run `mise run front:generate`.")
    return FileResponse(page, media_type="text/html")


@app.get("/user/login")
def user_login_page():
    return front_page()


@app.get("/user/algorithms")
def user_algorithms_page():
    return front_page()


@app.get("/user/execute/{manifest_id}")
def user_execute_page(manifest_id: str):
    return front_page()


# Declared last: a mount at the root answers every path that no route above takes.
if os.path.isdir(FRONT_DIR):
    app.mount("/", StaticFiles(directory=FRONT_DIR, html=True), name="front")


if __name__ == "__main__":
    import uvicorn # debugging
    uvicorn.run(app, host="0.0.0.0", port=8000)