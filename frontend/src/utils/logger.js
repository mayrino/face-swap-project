// Logger utility for frontend
const LOG_LEVELS = {
  ERROR: 0,
  WARN: 1,
  INFO: 2,
  DEBUG: 3
};

class Logger {
  constructor() {
    // Check if we're in development mode
    this.isDevelopment = import.meta.env.DEV || process.env.NODE_ENV === 'development';
    
    // Set default log level based on environment
    if (this.isDevelopment) {
      this.currentLevel = LOG_LEVELS.DEBUG; // Set to DEBUG in development
    } else {
      this.currentLevel = LOG_LEVELS.INFO; // Default to INFO in production
    }
  }

  /**
   * Set the log level
   */
  setLevel(level) {
    if (typeof level === 'string') {
      this.currentLevel = LOG_LEVELS[level.toUpperCase()] || LOG_LEVELS.INFO;
    } else {
      this.currentLevel = level;
    }
  }

  /**
   * Check if a log level should be printed
   */
  shouldLog(level) {
    return this.isDevelopment && level <= this.currentLevel;
  }

  /**
   * Log info messages
   */
  info(...messages) {
    if (!this.shouldLog(LOG_LEVELS.INFO)) return;
    console.info('[INFO]', ...messages);
  }

  /**
   * Log warning messages
   */
  warn(...messages) {
    if (!this.shouldLog(LOG_LEVELS.WARN)) return;
    console.warn('[WARN]', ...messages);
  }

  /**
   * Log error messages
   */
  error(...messages) {
    if (!this.shouldLog(LOG_LEVELS.ERROR)) return;
    console.error('[ERROR]', ...messages);
  }

  /**
   * Log debug messages (only in development)
   */
  debug(...messages) {
    if (!this.shouldLog(LOG_LEVELS.DEBUG)) return;
    console.debug('[DEBUG]', ...messages);
  }

  /**
   * Log with a specific level
   */
  log(level, ...messages) {
    let logLevel;
    if (typeof level === 'string') {
      logLevel = LOG_LEVELS[level.toUpperCase()];
      if (logLevel === undefined) {
        if (this.shouldLog(LOG_LEVELS.INFO)) {
          console.log(`[${level.toUpperCase()}]`, ...messages);
        }
        return;
      }
    } else {
      logLevel = level;
    }
    
    if (!this.shouldLog(logLevel)) return;
    
    switch (logLevel) {
      case LOG_LEVELS.INFO:
        this.info(...messages);
        break;
      case LOG_LEVELS.WARN:
        this.warn(...messages);
        break;
      case LOG_LEVELS.ERROR:
        this.error(...messages);
        break;
      case LOG_LEVELS.DEBUG:
        this.debug(...messages);
        break;
    }
  }
}

// Create a singleton instance
const logger = new Logger();

export default logger;