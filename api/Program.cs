// ASP.NET Core prototype of the widget API. Same contract as serve.py (see README), always on MSSQL.
using System.Security.Cryptography;
using System.Threading.RateLimiting;
using Microsoft.AspNetCore.Http.Features;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.Data.SqlClient;

const string Api = "/api/talep";
const int MaxFile = 5 * 1024 * 1024, MaxBody = MaxFile + 1024 * 1024;

var builder = WebApplication.CreateBuilder(args);
var config = builder.Configuration;
var db = new Db(new SqlConnectionStringBuilder
{
    DataSource = $"{config["ISYS_DB_HOST"] ?? "127.0.0.1"},{config["ISYS_DB_PORT"] ?? "1433"}",
    InitialCatalog = config["ISYS_DB_NAME"] ?? "ISYS",
    UserID = config["ISYS_DB_USER"] ?? "sa",
    Password = config["ISYS_DB_PASSWORD"] ?? throw new InvalidOperationException("ISYS_DB_PASSWORD gerekli."),
    // The local container has a self-signed certificate.
    TrustServerCertificate = config.GetValue("ISYS_DB_TRUST_CERTIFICATE", builder.Environment.IsDevelopment()),
}.ConnectionString);
var sites = new Sites(db, allowLocal: builder.Environment.IsDevelopment());
var uploads = Path.GetFullPath(config["ISYS_UPLOADS"] ?? Path.Combine(Path.GetTempPath(), "isys-uploads"));

builder.WebHost.ConfigureKestrel(o => o.Limits.MaxRequestBodySize = MaxBody);
builder.Services.Configure<FormOptions>(o => o.MultipartBodyLengthLimit = MaxBody);
// Names go out as they are written: TalepNo, not talepNo.
builder.Services.ConfigureHttpJsonOptions(o => o.SerializerOptions.PropertyNamingPolicy = null);
// Only the sites with an active Widgets row may call the API from a browser.
builder.Services.AddCors(o => o.AddDefaultPolicy(p => p
    .SetIsOriginAllowed(sites.Allows).WithMethods("GET", "POST").WithHeaders("Content-Type")));
// Per address: people on campus may share one, so the limits are generous and configurable.
builder.Services.AddRateLimiter(o =>
{
    o.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
    o.OnRejected = async (c, stop) => await c.HttpContext.Response.WriteAsJsonAsync(
        new { Mesaj = "Çok sık istek gönderildi. Bir dakika sonra tekrar deneyin." }, stop);
    Limit("gonder", config.GetValue("ISYS_LIMIT_POST", 10));
    Limit("sorgu", config.GetValue("ISYS_LIMIT_QUERY", 30));
    void Limit(string name, int perMinute) => o.AddPolicy(name, http => RateLimitPartition.GetFixedWindowLimiter(
        http.Connection.RemoteIpAddress?.ToString() ?? "",
        _ => new FixedWindowRateLimiterOptions { PermitLimit = perMinute, Window = TimeSpan.FromMinutes(1) }));
});

var app = builder.Build();
app.UseExceptionHandler(e => e.Run(http =>
{
    // Details go to the log only, never to the visitor.
    http.Response.StatusCode = StatusCodes.Status500InternalServerError;
    return http.Response.WriteAsJsonAsync(new { });
}));
app.Use((http, next) =>
{
    http.Response.Headers.XContentTypeOptions = "nosniff";
    http.Response.Headers.CacheControl = "no-store";
    return next();
});
app.UseCors();
app.UseRateLimiter();

app.MapGet(Api + "/secenekler", async () => new Dictionary<string, object>
{
    ["TalepTipis"] = await db.Rows("SELECT TalepTipiID, TalepTipiAdi FROM TalepTipis"),
    ["Birimlers"] = await db.Rows("SELECT BirimID, BirimAdi FROM Birimlers"),
    ["Konus"] = await db.Rows("SELECT KonuID, KonuAdi, KonuSiraNo FROM Konus"),
    ["KullaniciTipis"] = await db.Rows("SELECT KullaniciTipiID, KullaniciTipiAdi FROM KullaniciTipis"),
});

app.MapGet(Api + "/widget/{kod}", async (string kod, HttpRequest request) =>
{
    var row = (await db.Rows("""
        SELECT WidgetKodu, SiteAdi, BirimID, Konum, Gorunum, AltBosluk, KvkkUrl, AlanAdi
        FROM Widgets WHERE WidgetKodu = @kod AND KayitDurumID = 1
        """, ("kod", kod))).FirstOrDefault();
    var asker = request.Headers.Origin.FirstOrDefault() ?? request.Headers.Referer.FirstOrDefault();
    if (row is null || (asker is not null && !sites.IsHost(asker, (string)row["AlanAdi"]!)))
        return Results.Json(new { }, statusCode: 404);
    row.Remove("AlanAdi");
    return Results.Json(row);
});

app.MapGet(Api + "/{talepNo}", async (string talepNo) =>
{
    var row = (await db.Rows("""
        SELECT t.TalepNo, d.[DurumAdı] AS DurumAdi, d.DurumAciklama, tt.TalepTipiAdi, b.BirimAdi, k.KonuAdi,
               t.TalepTarihi, t.TalepIslemeAlinmaTarihi, t.TalepSonlanmaTarihi, t.CevapAciklama,
               t.cevapdosyaurl, t.Aciklama, t.dosyaurl
        FROM Taleps t
        JOIN Durums d ON d.DurumID = t.DurumID
        JOIN TalepTipis tt ON tt.TalepTipiID = t.TalepTipiID
        JOIN Birimlers b ON b.BirimID = t.BirimID
        JOIN Konus k ON k.KonuID = t.KonuID
        WHERE t.TalepNo = @no AND t.KayitDurumID = 1
        """, ("no", talepNo.Trim().ToUpperInvariant()))).FirstOrDefault();
    if (row is null) return Results.Json(new { }, statusCode: 404);
    // Where the file is kept stays on the server.
    row["dosyaurl"] = Path.GetFileName((string?)row["dosyaurl"]);
    return Results.Json(row);
}).RequireRateLimiting("sorgu");

app.MapPost(Api, async (HttpRequest request) =>
{
    if (!sites.Allows(request.Headers.Origin.ToString()))
        return Results.Json(new { }, statusCode: 403);
    if (!request.HasFormContentType) return Bad("Form okunamadı.");
    IFormCollection form;
    try { form = await request.ReadFormAsync(); }
    catch (Exception e) when (e is InvalidDataException or BadHttpRequestException { StatusCode: 413 })
    {
        return Results.Json(new { Mesaj = "Gönderilen dosya çok büyük." }, statusCode: 413);
    }

    var row = new Dictionary<string, object?>();
    foreach (var name in new[] { "TalepTipiID", "BirimID", "KonuID", "KullaniciTipiID" })
    {
        if (!int.TryParse(form[name], out var id)) return Bad("Zorunlu alanları doldurun.");
        row[name] = id;
    }
    foreach (var (name, max) in new[] { ("TalepKisiAdi", 100), ("TalepKisiSoyadi", 100),
        ("TalepKisiEposta", 200), ("TalepKisiTelefon", 20), ("Aciklama", 4000) })
    {
        // A browser sends line breaks as CRLF, its maxlength counts them as one.
        var value = form[name].ToString().Trim().ReplaceLineEndings("\n");
        if (value.Length == 0) return Bad("Zorunlu alanları doldurun.");
        if (value.Length > max) return Bad("Alanlardan biri çok uzun.");
        row[name] = value;
    }
    if (!System.Net.Mail.MailAddress.TryCreate((string)row["TalepKisiEposta"]!, out _))
        return Bad("E-posta adresini kontrol edin.");
    if (((string)row["TalepKisiTelefon"]!) is not { Length: 11 } phone || !phone.All(char.IsAsciiDigit))
        return Bad("Telefon numarasını kontrol edin.");

    string? folder = null;
    if (form.Files.GetFile("dosyaurl") is { Length: > 0 } file)
    {
        if (file.Length > MaxFile) return Bad("Dosya en fazla 5 MB olabilir.");
        if (!await FileCheck.Matches(file)) return Bad($"Bu dosya türü kabul edilmiyor. Kabul edilenler: {FileCheck.Names}.");
        // A random folder outside the web root; the visitor's name is only the last part.
        var id = Guid.NewGuid().ToString("N");
        var fileName = FileCheck.SafeName(file.FileName);
        folder = Directory.CreateDirectory(Path.Combine(uploads, id)).FullName;
        await using var target = File.Create(Path.Combine(folder, fileName));
        await file.CopyToAsync(target);
        row["dosyaurl"] = $"{id}/{fileName}";
    }

    var number = Convert.ToHexString(RandomNumberGenerator.GetBytes(4));
    row["TalepNo"] = number;
    // İŞYS keeps Turkish local time without an offset.
    row["TalepTarihi"] = TimeZoneInfo.ConvertTimeBySystemTimeZoneId(DateTime.UtcNow, "Europe/Istanbul");
    row["DurumID"] = row["KayitDurumID"] = 1;
    string? Source(string name, int max) => form[name].ToString() is { Length: > 0 } v ? v[..Math.Min(v.Length, max)] : null;
    var source = new Dictionary<string, object?>
    {
        ["WidgetKodu"] = Source("WidgetKodu", 50), ["SayfaUrl"] = Source("pageUrl", 1000),
        ["SayfaBasligi"] = Source("pageTitle", 300), ["Tarayici"] = Source("browser", 50),
        ["IsletimSistemi"] = Source("operatingSystem", 50), ["CihazTipi"] = Source("deviceType", 50),
    };
    try { await db.AddTalep(row, source); }
    catch (Exception e)
    {
        if (folder is not null) Directory.Delete(folder, true);
        // 547: a list id that is not in its table.
        if (e is SqlException { Number: 547 }) return Bad("Seçimlerden biri geçersiz.");
        throw;
    }
    return Results.Json(new { TalepNo = number });
}).RequireRateLimiting("gonder");

app.Run();

static IResult Bad(string message) => Results.Json(new { Mesaj = message }, statusCode: 400);

/// <summary>Parameterised queries only; rows come back as column name → value.</summary>
class Db(string connectionString)
{
    public async Task<List<Dictionary<string, object?>>> Rows(string sql, params (string Name, object Value)[] values)
    {
        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        await using var command = new SqlCommand(sql, connection);
        foreach (var (name, value) in values) command.Parameters.AddWithValue(name, value);
        await using var reader = await command.ExecuteReaderAsync();
        var rows = new List<Dictionary<string, object?>>();
        while (await reader.ReadAsync())
            rows.Add(Enumerable.Range(0, reader.FieldCount)
                .ToDictionary(reader.GetName, i => reader.IsDBNull(i) ? null : reader.GetValue(i)));
        return rows;
    }

    /// <summary>The request and where it came from, together or not at all. Keys are fixed column names.</summary>
    public async Task AddTalep(Dictionary<string, object?> row, Dictionary<string, object?> source)
    {
        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        await using var command = new SqlCommand($"""
            SET XACT_ABORT ON;
            BEGIN TRANSACTION;
            INSERT INTO Taleps ({string.Join(", ", row.Keys)}) VALUES (@{string.Join(", @", row.Keys)});
            INSERT INTO TalepKaynaklari (TalepID, WidgetID, SayfaUrl, SayfaBasligi, Tarayici, IsletimSistemi, CihazTipi)
            VALUES (SCOPE_IDENTITY(), (SELECT WidgetID FROM Widgets WHERE WidgetKodu = @WidgetKodu),
                    @SayfaUrl, @SayfaBasligi, @Tarayici, @IsletimSistemi, @CihazTipi);
            COMMIT;
            """, connection);
        foreach (var (name, value) in row.Concat(source)) command.Parameters.AddWithValue(name, value ?? DBNull.Value);
        await command.ExecuteNonQueryAsync();
    }
}

/// <summary>Which sites may use the API: the active rows of Widgets, read again every minute.</summary>
class Sites(Db db, bool allowLocal)
{
    private HashSet<string> hosts = [];
    private DateTime readAt;

    public bool Allows(string origin)
    {
        if (DateTime.UtcNow - readAt > TimeSpan.FromMinutes(1))
        {
            hosts = db.Rows("SELECT AlanAdi FROM Widgets WHERE KayitDurumID = 1").GetAwaiter().GetResult()
                .Select(r => (string)r["AlanAdi"]!).ToHashSet(StringComparer.OrdinalIgnoreCase);
            readAt = DateTime.UtcNow;
        }
        return hosts.Any(host => IsHost(origin, host));
    }

    public bool IsHost(string address, string host) => Uri.TryCreate(address, UriKind.Absolute, out var uri)
        && ((uri.Scheme == "https" && uri.IsDefaultPort && uri.Host.Equals(host, StringComparison.OrdinalIgnoreCase))
            || (allowLocal && uri.IsLoopback));
}

/// <summary>An attachment's first bytes must match its extension.</summary>
static class FileCheck
{
    private static readonly Dictionary<string, byte[]> Types = new(StringComparer.OrdinalIgnoreCase)
    {
        [".pdf"] = "%PDF-"u8.ToArray(), [".png"] = [0x89, 0x50, 0x4E, 0x47], [".jpg"] = [0xFF, 0xD8, 0xFF],
        [".jpeg"] = [0xFF, 0xD8, 0xFF], [".docx"] = [0x50, 0x4B, 0x03, 0x04], [".txt"] = [],
    };
    public static string Names => string.Join(", ", Types.Keys.Select(k => k[1..]));

    public static async Task<bool> Matches(IFormFile file)
    {
        if (!Types.TryGetValue(Path.GetExtension(file.FileName), out var start)) return false;
        await using var stream = file.OpenReadStream();
        var head = new byte[Math.Min(512, file.Length)];
        await stream.ReadExactlyAsync(head);
        // Plain text has no signature, but it never holds a zero byte.
        return start.Length > 0 ? head.AsSpan().StartsWith(start) : !head.Contains((byte)0);
    }

    public static string SafeName(string name)
    {
        name = name.Split('/', '\\')[^1];
        name = string.Concat(name.Select(c => char.IsLetterOrDigit(c) || c is '.' or '-' or '_' or ' ' ? c : '_'));
        return name.Length > 100 ? name[^100..].TrimStart() : name;
    }
}
