import { createHighlighterCoreSync } from 'shiki/core'
import { createJavaScriptRegexEngine } from 'shiki/engine/javascript'
import json from 'shiki/langs/json.mjs'
import githubLightHighContrast from 'shiki/themes/github-light-high-contrast.mjs'

export type CodeLanguage = 'json'

// the JavaScript regex engine highlights synchronously, without the Oniguruma WebAssembly module
const highlighter = createHighlighterCoreSync({
  themes: [githubLightHighContrast],
  langs: [json],
  engine: createJavaScriptRegexEngine(),
})

// coloured spans of the code, to place inside a pre
export function highlight(code: string, lang: CodeLanguage): string {
  return highlighter.codeToHtml(code, { lang, theme: 'github-light-high-contrast', structure: 'inline' })
}
