// Browser-compatible JavaScript version using OpenTelemetry global object
const { SamplingDecision } = OpenTelemetry;

class CompositeSpanNameIgnoreSampler {
    constructor(ignoredPatterns, baseSampler) {
        this.ignoredPatterns = ignoredPatterns || []
        this.baseSampler = baseSampler
    }

    shouldSample(context, traceId, spanName, spanKind, attributes, links) {
        const shouldIgnore = this.ignoredPatterns.some((pattern) =>
            pattern instanceof RegExp ? pattern.test(spanName) : pattern === spanName
        )

        if (shouldIgnore) {
            return { 
                decision: SamplingDecision?.NOT_RECORD || 0,
                attributes: {},
                traceState: undefined
            }
        }

        return this.baseSampler.shouldSample(context, traceId, spanName, spanKind, attributes, links)
    }

    toString() {
        return `CompositeSpanNameIgnoreSampler{ignoredPatterns: ${this.ignoredPatterns.length}}`
    }
}

// Make available globally for browser usage
if (typeof window !== 'undefined') {
    window.CompositeSpanNameIgnoreSampler = CompositeSpanNameIgnoreSampler
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { CompositeSpanNameIgnoreSampler }
}

// Usage example:
/*
// Assumes OpenTelemetry is loaded globally, e.g.:
// <script src="https://unpkg.com/@opentelemetry/api@latest/build/esm/index.js"></script>
// <script src="sampler.js"></script>

const ignoreSampler = new CompositeSpanNameIgnoreSampler([
    'health-check',
    'metrics',
    /^internal-.+/  // Regex to ignore spans starting with "internal-"
])

// Use with your tracer provider
const provider = new OpenTelemetry.WebTracerProvider({
    sampler: ignoreSampler
})
*/ 