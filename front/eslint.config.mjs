import antfu from '@antfu/eslint-config'

const userApiOnly = 'Only user/api.ts calls the API: import its functions.'

export default antfu(
  {
    typescript: true,
    vue: true,
    stylistic: {
      overrides: {
        'antfu/curly': 'off',
        'curly': ['error', 'all'],
        'style/brace-style': [
          'error',
          'stroustrup',
          { allowSingleLine: false },
        ],
        'style/multiline-ternary': ['error', 'always'],
      },
    },
    toml: false,
    pnpm: false,
    markdown: false,
    ignores: [
      '.records/',
      'user/fixtures/',
    ],
  },
  {
    ignores: ['user/api.ts', 'scripts/**'],
    rules: {
      'no-restricted-globals': [
        'error',
        ...['fetch', '$fetch', 'useFetch'].map(name => ({ name, message: userApiOnly })),
      ],
      'no-restricted-properties': [
        'error',
        ...['window', 'globalThis'].map(object => ({ object, property: 'fetch', message: userApiOnly })),
      ],
      'no-restricted-imports': [
        'error',
        {
          paths: ['#imports', '#app', 'nuxt/app'].map(name => ({
            name,
            importNames: ['useFetch', '$fetch'],
            message: userApiOnly,
          })),
        },
      ],
    },
  },
  {
    files: ['user/**'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          patterns: [
            {
              regex: '^(vue|nuxt|#|~|h3)|\\.vue$',
              message: 'The user module prepares what the user pages display, out of the framework: the views of app/views hold the framework code.',
            },
          ],
        },
      ],
    },
  },
  {
    files: ['app/**'],
    rules: {
      'vue/no-restricted-block': [
        'error',
        {
          element: 'style',
          message: 'The front holds no style: compose the components of the DSFR and of the site of the registry.',
        },
      ],
    },
  },
)
