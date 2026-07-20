using System.Net;
using System.Text;

namespace Sts2AutoBattleBridge;

public sealed class BridgeServer
{
    private readonly HttpListener _listener = new();
    private readonly ICombatStateProvider _stateProvider;
    private readonly IActionExecutor _actionExecutor;
    private readonly IRunStateProvider? _runStateProvider;
    private readonly IMapNodeExecutor? _mapNodeExecutor;
    private readonly CancellationTokenSource _shutdown = new();

    public BridgeServer(
        ICombatStateProvider stateProvider,
        IActionExecutor actionExecutor,
        IRunStateProvider? runStateProvider = null,
        IMapNodeExecutor? mapNodeExecutor = null,
        string prefix = "http://127.0.0.1:17320/")
    {
        _stateProvider = stateProvider;
        _actionExecutor = actionExecutor;
        _runStateProvider = runStateProvider;
        _mapNodeExecutor = mapNodeExecutor;
        _listener.Prefixes.Add(prefix);
    }

    public void Start()
    {
        _listener.Start();
        _ = Task.Run(() => ListenLoop(_shutdown.Token));
    }

    public void Stop()
    {
        _shutdown.Cancel();
        if (_listener.IsListening)
        {
            _listener.Stop();
        }
    }

    private async Task ListenLoop(CancellationToken cancellationToken)
    {
        while (!cancellationToken.IsCancellationRequested && _listener.IsListening)
        {
            HttpListenerContext context;
            try
            {
                context = await _listener.GetContextAsync();
            }
            catch (HttpListenerException)
            {
                return;
            }
            catch (ObjectDisposedException)
            {
                return;
            }

            _ = Task.Run(() => HandleRequest(context), cancellationToken);
        }
    }

    private async Task HandleRequest(HttpListenerContext context)
    {
        try
        {
            if (context.Request.HttpMethod == "GET" && context.Request.Url?.AbsolutePath == "/state/combat")
            {
                await WriteJson(context, _stateProvider.GetCombatStateJson());
                return;
            }

            if (context.Request.HttpMethod == "GET" && context.Request.Url?.AbsolutePath == "/health")
            {
                await WriteJson(context, BridgeJson.Serialize(new HealthResult(true, "sts2-auto-battle-bridge", "0.9.0")));
                return;
            }

            if (context.Request.HttpMethod == "GET" && context.Request.Url?.AbsolutePath == "/state/run")
            {
                if (_runStateProvider is null)
                {
                    context.Response.StatusCode = 503;
                    await WriteJson(context, BridgeJson.Serialize(new BridgeResult(false, "run state unavailable")));
                    return;
                }
                await WriteJson(context, _runStateProvider.GetRunStateJson());
                return;
            }

            if (context.Request.HttpMethod == "POST" && context.Request.Url?.AbsolutePath == "/actions/select-map-node")
            {
                if (_mapNodeExecutor is null)
                {
                    context.Response.StatusCode = 503;
                    await WriteJson(context, BridgeJson.Serialize(new BridgeResult(false, "map executor unavailable")));
                    return;
                }
                using var reader = new StreamReader(context.Request.InputStream, context.Request.ContentEncoding);
                await WriteJson(context, _mapNodeExecutor.SelectMapNodeJson(await reader.ReadToEndAsync()));
                return;
            }

            if (context.Request.HttpMethod == "POST" && context.Request.Url?.AbsolutePath == "/actions/execute")
            {
                using var reader = new StreamReader(context.Request.InputStream, context.Request.ContentEncoding);
                var actionJson = await reader.ReadToEndAsync();
                var resultJson = _actionExecutor.ExecuteActionJson(actionJson);
                await WriteJson(context, resultJson);
                return;
            }

            if (context.Request.HttpMethod == "POST" && context.Request.Url?.AbsolutePath == "/actions/execute-batch")
            {
                using var reader = new StreamReader(context.Request.InputStream, context.Request.ContentEncoding);
                var actionJson = await reader.ReadToEndAsync();
                var resultJson = _actionExecutor.ExecuteActionBatchJson(actionJson);
                await WriteJson(context, resultJson);
                return;
            }

            context.Response.StatusCode = 404;
            await WriteJson(context, BridgeJson.Serialize(new BridgeResult(false, "not found")));
        }
        catch (Exception ex)
        {
            context.Response.StatusCode = 500;
            await WriteJson(context, BridgeJson.Serialize(new BridgeResult(false, ex.Message)));
        }
    }

    private static async Task WriteJson(HttpListenerContext context, string json)
    {
        var bytes = Encoding.UTF8.GetBytes(json);
        context.Response.ContentType = "application/json; charset=utf-8";
        context.Response.ContentLength64 = bytes.Length;
        await context.Response.OutputStream.WriteAsync(bytes);
        context.Response.Close();
    }
}
