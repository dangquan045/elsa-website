$('document').ready(() => {

    console.log('ENVIRON', ENVIRON);

    const SERVICE_NAME = 'website';
    const ENVRIONMENT = ENVIRON == 'PROD' ? 'production' : 'staging';
    const SIGNOZ_ACCESS_TOKEN = "uMIiE1bgUJ6yqweLTX8sKRiPXaqtBrWKrAeD";
    const SIGNOZ_TRACE_URL = `https://ingest.in.signoz.cloud:443/v1/traces`;

    const { 
            defaultResource, 
            resourceFromAttributes, 
            ZoneContextManager, 
            OTLPTraceExporter,
            BatchSpanProcessor,
            ConsoleSpanExporter,
            SimpleSpanProcessor,
            TraceIdRatioBasedSampler
        } = OpenTelemetry;

        const otlpExporter = new OTLPTraceExporter({
            url: SIGNOZ_TRACE_URL,
            headers: {
                "signoz-access-token": SIGNOZ_ACCESS_TOKEN
            }
        })

        const batchProcessor = new BatchSpanProcessor(otlpExporter)

        const consoleExporter = new ConsoleSpanExporter()
        const consoleProcessor = new SimpleSpanProcessor(consoleExporter)

        const spanProcessors = [batchProcessor, consoleProcessor]

        const traceSampler = new CompositeSpanNameIgnoreSampler(
            [
                "resourceFetch",
            ],
            new TraceIdRatioBasedSampler(1)
        )

        const resource = defaultResource().merge(
            resourceFromAttributes({
                "service.name": SERVICE_NAME,
                "deployment.environment": ENVRIONMENT,
                "service.version": "0.1.0"
            })
        )

        const traceProvider = new SessionTracerProvider(
            {
                resource: resource,
                spanProcessors: spanProcessors,
                sampler: traceSampler
            },
            {
                storage: "cookies",
                sessionTTL: 5 * 60 * 1000 // 5 minutes
            }
        )

        traceProvider.register({
            contextManager: new ZoneContextManager()
        })
})