from contextlib import contextmanager
from typing import Optional, Sequence, Callable, List
from opentelemetry.instrumentation.django import DjangoInstrumentor
from opentelemetry import metrics, trace
from opentelemetry.context import Context
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.botocore import BotocoreInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics._internal.export import PeriodicExportingMetricReader
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace.sampling import Sampler, SamplingResult, Decision, _get_parent_trace_state
from opentelemetry.trace import SpanKind, Link, TraceState
from opentelemetry.util.types import Attributes
from sentry_sdk import capture_exception as sentry_capture_exception, start_span as sentry_start_span
import logging
from .utils import feature_flag_manager
logger = logging.getLogger(__name__)

class DroppingSampler(Sampler):
    def __init__(self, predicates: List[Callable[[str], bool]]):
        self.predicates = predicates

    def should_sample(
            self,
            parent_context: Optional[Context],
            trace_id: int,
            name: str,
            kind: Optional[SpanKind] = None,
            attributes: Attributes = None,
            links: Optional[Sequence[Link]] = None,
            trace_state: Optional[TraceState] = None,
    ) -> SamplingResult:
        for predicate in self.predicates:
            if predicate(name):
                return SamplingResult(
                    decision=Decision.DROP,
                    attributes=None,
                    trace_state=_get_parent_trace_state(parent_context),
                )
        return SamplingResult(
            decision=Decision.RECORD_AND_SAMPLE,
            attributes=attributes,
            trace_state=_get_parent_trace_state(parent_context),
        )

    def get_description(self) -> str:
        return "DroppingSampler"


def add_open_telemetry_spans(_, __, event_dict):
    span = trace.get_current_span()
    if not span.is_recording():
        event_dict["span"] = None
        return event_dict

    ctx = span.get_span_context()
    event_dict["span_id"] = format(ctx.span_id, "016x")
    event_dict["trace_id"] = format(ctx.trace_id, "032x")
    event_dict["trace_flags"] = ctx.trace_flags
    return event_dict


@contextmanager
def start_span(module_name: str, op: str, description: str):
    otel_span = None
    sentry_span = None

    if feature_flag_manager.is_signoz_enabled():
        tracer = trace.get_tracer(module_name)
        otel_span = tracer.start_span(name=op, attributes={"description": description})
        otel_span.__enter__()

    if feature_flag_manager.is_sentry_enabled():
        sentry_span = sentry_start_span(op=op, description=description)
        sentry_span.__enter__()

    try:
        yield otel_span
    finally:
        if otel_span:
            otel_span.__exit__(None, None, None)
        if sentry_span:
            sentry_span.__exit__(None, None, None)


def capture_exception(e: Exception):
    if feature_flag_manager.is_signoz_enabled():
        # Capture the exception using OpenTelemetry
        span = trace.get_current_span()
        if span.is_recording():
            span.record_exception(e)
    if feature_flag_manager.is_sentry_enabled():
        sentry_capture_exception(e)


# This function is called in the main.py file to set up OpenTelemetry
def setup_otel():
    logger.info("OpenTelemetry is initializing")
    if feature_flag_manager.is_signoz_enabled():
        logger.info("Signoz otel integration is enabled")
        # Set up metrics
        metrics.set_meter_provider(
            MeterProvider(
                metric_readers=[PeriodicExportingMetricReader(OTLPMetricExporter())],
            )
        )

        # Set up tracing
        provider = TracerProvider(sampler=DroppingSampler(
            predicates=[
                lambda name: name.startswith("SQS."),
                lambda name: name.startswith("S3.")
            ])
        )
        span_exporter = OTLPSpanExporter()
        provider.add_span_processor(BatchSpanProcessor(span_exporter))
        trace.set_tracer_provider(provider)

        RequestsInstrumentor().instrument()
        BotocoreInstrumentor().instrument()
        DjangoInstrumentor().instrument()
