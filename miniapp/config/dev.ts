module.exports = {
  env: {
    NODE_ENV: '"development"',
  },
  defineConstants: {
    TARO_APP_API_BASE: '"http://127.0.0.1:8000"',
  },
  mini: {
    // Avoid prebundle crash: options.roots.map is not a function
    prebundle: { enable: false },
  },
  h5: {},
}
