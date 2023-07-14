
function addScript( src, callback ) {
    var s = document.createElement( 'script' );
    s.setAttribute( 'src', src );
    s.onload=callback;
    document.body.appendChild( s );
}
var sentry_sdk_script = document.createElement('script');

sentry_sdk_script.setAttribute('src','https://browser.sentry-cdn.com/6.16.1/bundle.tracing.min.js');
sentry_sdk_script.setAttribute('integrity','sha384-hySah00SvKME+98UjlzyfP852AXjPPTh2vgJu26gFcwTlZ02/zm82SINaKTKwIX2');
sentry_sdk_script.setAttribute('crossorigin','anonymous');


sentry_sdk_script.onload = function() {
    var _environment = window.location.hostname
    Sentry.init({
        dsn: "https://5dcc3603b5334f37aa2b5ddcbcd3dcc8@o83917.ingest.sentry.io/5597868",
        // this assumes your build process sets "npm_package_version" in the env
        release: "website@2021",
        integrations: [new Sentry.Integrations.BrowserTracing()],
        environment: _environment,
        // We recommend adjusting this value in production, or using tracesSampler
        // for finer control
        ignoreErrors:[
            "zaloJSV2 is not defined"
        ],
        tracesSampleRate: 0.1,
        debug: true,
      });
}
document.body.appendChild(sentry_sdk_script);
function sentryLogException(err, jsonContext=null) {
    if (typeof window.Sentry != "undefined") {
        if (jsonContext){
            const scope = new Sentry.Scope();
            scope.setContext('info', jsonContext)
            Sentry.captureException(err, scope);
        } else
            Sentry.captureException(err);
    }
}
function sentryLogMessage(msg, jsonContext=null) {
    if (typeof window.Sentry != "undefined") {
        if (jsonContext) {
            const scope = new Sentry.Scope();
            scope.setContext('info', jsonContext)
            Sentry.captureMessage(msg, scope);
        } else
            Sentry.captureMessage(msg);
    }
}
