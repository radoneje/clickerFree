namespace ClickerFree.Worker;

public static class Pairing
{
    public static async Task<(string, string, string)?> ResumeOrPair(
        HttpClient http, WorkerConfig cfg, string secret, string lang, Action<string> log)
    {
        var (deviceId, credential) = Secrets.GetDeviceCredentials();
        var code = Secrets.Get("pairing-code");
        string Label(string key) => Messages.T(lang, key, new Dictionary<string, string> { ["code"] = code ?? "" });
        if (deviceId is not null && credential is not null &&
            await Service.IsLinked(http, cfg, deviceId, credential))
        {
            return (deviceId, credential, Label(code is null ? "pairing_confirmed" : "same_code"));
        }

        PairingResult? result = code is null ? null :
            await Service.FetchResult(http, cfg.Server, cfg.InstallId, secret, code);
        if (result is null || result.Status == "expired")
        {
            var key = code is null && deviceId is null ? "pairing_code" : "new_code";
            code = (await Service.RequestCode(http, cfg.Server, cfg, secret)).Code;
            Secrets.Set("pairing-code", code);
            log(Label(key));
            result = null;
        }
        else if (result.Status == "pending")
        {
            log(Label("same_code"));
        }

        var deadline = DateTime.UtcNow.AddMinutes(5);
        while (DateTime.UtcNow < deadline)
        {
            result ??= await Service.FetchResult(http, cfg.Server, cfg.InstallId, secret, code!);
            if (result.Status == "confirmed" && result.DeviceId is not null && result.Credential is not null)
            {
                Secrets.StoreDeviceCredentials(result.DeviceId, result.Credential);
                return (result.DeviceId, result.Credential, Label("linked_code"));
            }
            if (result.Status == "expired") break;
            result = null;
            await Task.Delay(2000);
        }
        log(Messages.T(lang, "pairing_expired"));
        return null;
    }
}
