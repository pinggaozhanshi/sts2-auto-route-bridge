using System.Net;
using System.Text;

namespace Sts2AutoRouteBridge;

public sealed class RouteBridgeServer
{
    private readonly HttpListener _listener = new();
    private readonly IRunStateProvider _runStateProvider;
    private readonly IMapNodeExecutor _mapNodeExecutor;
    private readonly CancellationTokenSource _shutdown = new();

    public RouteBridgeServer(
        IRunStateProvider runStateProvider,
        IMapNodeExecutor mapNodeExecutor,
        string prefix = "http://127.0.0.1:17320/")
    {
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
            _listener.Stop();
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
            var path = context.Request.Url?.AbsolutePath;
            if (context.Request.HttpMethod == "GET" && path == "/health")
            {
                await WriteJson(context, BridgeJson.Serialize(
                    new HealthResult(true, "sts2-auto-route-bridge", "0.10.1")));
                return;
            }

            if (context.Request.HttpMethod == "GET" && path == "/state/run")
            {
                await WriteJson(context, _runStateProvider.GetRunStateJson());
                return;
            }

            if (context.Request.HttpMethod == "POST" && path == "/actions/select-map-node")
            {
                using var reader = new StreamReader(
                    context.Request.InputStream, context.Request.ContentEncoding);
                await WriteJson(context, _mapNodeExecutor.SelectMapNodeJson(
                    await reader.ReadToEndAsync()));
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
