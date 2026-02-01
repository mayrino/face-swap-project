<template>
  <div id="app">
    <header>
      <h1>{{ $t('common.title') }}</h1>
    </header>
    <main>
      <router-view />
    </main>
  </div>
</template>

<script>
export default {
  name: 'App'
}
</script>

<style>
* {
  box-sizing: border-box;
}

html {
  font-size: 16px;
}

body {
  margin: 0;
  padding: 0;
  min-width: 320px;
}

#app {
  font-family: Avenir, Helvetica, Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-align: center;
  color: #2c3e50;
  margin-top: 60px;
  padding: 0 15px;
}

/* Global responsive adjustments */
@media screen and (max-width: 768px) {
  html {
    font-size: 15px;
  }

  #app {
    margin-top: 30px;
    padding: 0 10px;
  }

  header h1 {
    font-size: 1.5rem;
  }
}

@media screen and (max-width: 480px) {
  html {
    font-size: 14px;
  }

  #app {
    margin-top: 20px;
    padding: 0 8px;
  }

  header h1 {
    font-size: 1.3rem;
  }
}

/* Touch-friendly button sizes */
@media (hover: none) and (pointer: coarse) {
  button, .btn, input[type="button"], input[type="submit"] {
    min-height: 44px;
  }
}
</style>