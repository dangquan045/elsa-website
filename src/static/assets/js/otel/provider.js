// Browser-compatible JavaScript version using OpenTelemetry global object
const { trace, context, TraceFlags, WebTracerProvider } = OpenTelemetry;

const TRACE_ID_KEY = "otel_trace_id"
const TRACE_EXPIRY_KEY = "otel_trace_expiry"

// Generate trace ID using timestamp and random values
function generateTraceId() {
    const timestamp = Date.now().toString(16).padStart(12, '0') // 12 hex chars
    const randomPart = Math.random().toString(16).substr(2, 20).padStart(20, '0') // 20 hex chars
    return (timestamp + randomPart).substr(0, 32) // Ensure exactly 32 chars
}

class LocalStorageAdapter {
    getItem(key) {
        try {
            return localStorage.getItem(key)
        } catch (e) {
            console.warn('LocalStorage not available:', e)
            return null
        }
    }

    setItem(key, value) {
        try {
            localStorage.setItem(key, value)
        } catch (e) {
            console.warn('LocalStorage not available:', e)
        }
    }

    removeItem(key) {
        try {
            localStorage.removeItem(key)
        } catch (e) {
            console.warn('LocalStorage not available:', e)
        }
    }
}

class CookieStorageAdapter {
    getItem(key) {
        try {
            const name = key + "="
            const decodedCookie = decodeURIComponent(document.cookie)
            const cookies = decodedCookie.split(';')
            
            for (let cookie of cookies) {
                cookie = cookie.trim()
                if (cookie.indexOf(name) === 0) {
                    return cookie.substring(name.length)
                }
            }
            return null
        } catch (e) {
            console.warn('Cookie access failed:', e)
            return null
        }
    }

    setItem(key, value) {
        try {
            // Set cookie with expiration based on the session TTL
            const expiryTime = new Date(Date.now() + (10 * 60 * 1000)) // Default 10 minutes
            document.cookie = `${key}=${value}; expires=${expiryTime.toUTCString()}; path=/; domain=localhost; SameSite=Lax`
        } catch (e) {
            console.warn('Cookie setting failed:', e)
        }
    }

    removeItem(key) {
        try {
            document.cookie = `${key}=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/; domain=localhost`
        } catch (e) {
            console.warn('Cookie removal failed:', e)
        }
    }
}

class SessionTracer {
    constructor(baseTracer, options = {}) {
        this.baseTracer = baseTracer
        this.sessionTTL = options.sessionTTL || 5 * 60 * 1000
        this.sessionContext = null
        this.storage = options.storage === 'cookies' 
            ? new CookieStorageAdapter() 
            : new LocalStorageAdapter()
    }

    getSessionTraceId() {
        const traceId = this.storage.getItem(TRACE_ID_KEY)
        const expiry = this.storage.getItem(TRACE_EXPIRY_KEY)

        if (traceId && expiry && Date.now() < parseInt(expiry)) {
            return { traceId, isNew: false }
        }

        const newTraceId = generateTraceId()
        const newExpiry = Date.now() + this.sessionTTL

        this.storage.setItem(TRACE_ID_KEY, newTraceId)
        this.storage.setItem(TRACE_EXPIRY_KEY, newExpiry.toString())

        this.sessionContext = null
        return { traceId: newTraceId, isNew: true }
    }

    getSessionContext() {
        const { traceId: sessionTraceId } = this.getSessionTraceId()

        if (!this.sessionContext) {
            const spanContext = {
                traceId: sessionTraceId,
                spanId: sessionTraceId.substring(16, 32),
                traceFlags: TraceFlags?.SAMPLED || 1,
                isRemote: true
            }

            if (trace && context) {
                const rootContext = trace.setSpanContext(context.active(), spanContext)
                this.sessionContext = rootContext
            } else {
                this.sessionContext = null
            }
        }

        return this.sessionContext
    }

    startSpan(name, options, ctx) {
        const newExpiry = Date.now() + this.sessionTTL
        this.storage.setItem(TRACE_EXPIRY_KEY, newExpiry.toString())

        const parentContext = ctx || this.getSessionContext()
        
        if (this.baseTracer && this.baseTracer.startSpan) {
            return this.baseTracer.startSpan(name, options, parentContext)
        }

        // Fallback span implementation
        return {
            end: () => {},
            setAttributes: () => {},
            setStatus: () => {},
            recordException: () => {}
        }
    }

    startActiveSpan(name, optionsOrFn, ctxOrFn, fn) {
        const newExpiry = Date.now() + this.sessionTTL
        this.storage.setItem(TRACE_EXPIRY_KEY, newExpiry.toString())

        const parentContext = this.getSessionContext()

        if (this.baseTracer && this.baseTracer.startActiveSpan) {
            if (typeof optionsOrFn === "function") {
                return this.baseTracer.startActiveSpan(name, optionsOrFn)
            } else if (typeof ctxOrFn === "function") {
                return this.baseTracer.startActiveSpan(name, optionsOrFn, parentContext, ctxOrFn)
            } else {
                return this.baseTracer.startActiveSpan(name, optionsOrFn, ctxOrFn || parentContext, fn)
            }
        }

        // Fallback implementation
        const callback = typeof optionsOrFn === "function" ? optionsOrFn : 
                        typeof ctxOrFn === "function" ? ctxOrFn : fn

        if (callback) {
            const fallbackSpan = {
                end: () => {},
                setAttributes: () => {},
                setStatus: () => {},
                recordException: () => {}
            }
            return callback(fallbackSpan)
        }
    }
}

class SessionTracerProvider extends WebTracerProvider {
    constructor(config = {}, tracerOptions = {}) {
        super(config)
        this.tracerOptions = tracerOptions
        this.sessionTracers = new Map()
    }

    getTracer(name, version, options) {
        const key = `${name}@${version || 'latest'}`
        
        if (this.sessionTracers.has(key)) {
            return this.sessionTracers.get(key)
        }

        // Get the base tracer from parent WebTracerProvider
        const baseTracer = super.getTracer(name, version, options)
        
        // Wrap it with session functionality
        const sessionTracer = new SessionTracer(baseTracer, this.tracerOptions)
        this.sessionTracers.set(key, sessionTracer)
        return sessionTracer
    }
}

// Make classes available globally for browser usage
if (typeof window !== 'undefined') {
    window.SessionTracerProvider = SessionTracerProvider
    window.SessionTracer = SessionTracer
    window.LocalStorageAdapter = LocalStorageAdapter
    window.CookieStorageAdapter = CookieStorageAdapter
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { SessionTracerProvider, SessionTracer, LocalStorageAdapter, CookieStorageAdapter }
}


// Usage example:
/*
// Assumes OpenTelemetry is loaded globally, e.g.:
// <script src="https://unpkg.com/@opentelemetry/api@latest/build/esm/index.js"></script>
// <script src="https://unpkg.com/@opentelemetry/sdk-trace-web@latest/build/esm/index.js"></script>
// <script src="provider.js"></script>

const provider = new SessionTracerProvider({
    // WebTracerProvider config
}, {
    sessionTTL: 10 * 60 * 1000, // 10 minutes
    storage: 'cookies' // or 'localStorage'
})

const tracer = provider.getTracer('my-app', '1.0.0')
const span = tracer.startSpan('user-action')
span.setAttributes({ userId: '123', action: 'click' })
span.end()
*/ 