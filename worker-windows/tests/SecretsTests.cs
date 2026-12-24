using ClickerFree.Worker;
using Xunit;

namespace ClickerFree.Worker.Tests;

public class SecretsTests
{
    [Fact]
    public void FileStoreOptInRoundtrip()
    {
        var path = Path.Combine(Path.GetTempPath(), $"cf-secrets-{Guid.NewGuid():N}.json");
        var previous = Environment.GetEnvironmentVariable("CLICKERFREE_SECRET_FILE");
        Environment.SetEnvironmentVariable("CLICKERFREE_SECRET_FILE", path);
        try
        {
            var secret = Secrets.GetWorkerSecret();
            Assert.True(secret.Length >= 32);
            Assert.Equal(secret, Secrets.GetWorkerSecret());
            Secrets.StoreDeviceCredentials("device-1", "cred-1");
            var (deviceId, credential) = Secrets.GetDeviceCredentials();
            Assert.Equal("device-1", deviceId);
            Assert.Equal("cred-1", credential);
        }
        finally
        {
            Environment.SetEnvironmentVariable("CLICKERFREE_SECRET_FILE", previous);
            if (File.Exists(path)) File.Delete(path);
        }
    }

    sealed class Replies(params string[] replies) : HttpMessageHandler
    {
        readonly Queue<string> pending = new(replies);
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token)
            => Task.FromResult(new HttpResponseMessage(System.Net.HttpStatusCode.OK)
                { Content = new StringContent(pending.Dequeue()) });
    }

    [Fact]
    public async Task ResumeRestartAndRelink()
    {
        var path = Path.Combine(Path.GetTempPath(), $"cf-pair-{Guid.NewGuid():N}.json");
        var previous = Environment.GetEnvironmentVariable("CLICKERFREE_SECRET_FILE");
        Environment.SetEnvironmentVariable("CLICKERFREE_SECRET_FILE", path);
        try
        {
            Secrets.Set("pairing-code", "ABCDEFGH");
            using var http = new HttpClient(new Replies(
                """{"status":"pending"}""",
                """{"status":"confirmed","deviceId":"device","credential":"first"}""",
                """{"active":true}""", """{"active":false}""", """{"status":"expired"}""",
                """{"code":"BBBBCCCC","expiresAt":123}""",
                """{"status":"confirmed","deviceId":"device","credential":"second"}"""));
            var output = new List<string>();
            var cfg = new WorkerConfig { InstallId = "install" };
            var first = await Pairing.ResumeOrPair(http, cfg, "secret", "ru", output.Add);
            Assert.Equal("first", first!.Value.Item2);
            Assert.Contains("Мой код [ABCDEFGH], он не изменился.", output);
            var same = await Pairing.ResumeOrPair(http, cfg, "secret", "ru", output.Add);
            Assert.Contains("ABCDEFGH", same!.Value.Item3);
            var next = await Pairing.ResumeOrPair(http, cfg, "secret", "ru", output.Add);
            Assert.Equal("second", next!.Value.Item2);
            Assert.Equal("BBBBCCCC", Secrets.Get("pairing-code"));
        }
        finally
        {
            Environment.SetEnvironmentVariable("CLICKERFREE_SECRET_FILE", previous);
            File.Delete(path);
        }
    }
}
