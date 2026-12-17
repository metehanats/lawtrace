# Yerel geliştirme veritabanını (PostgreSQL 18) başlatır.
# Sunucu Windows servisi olarak kurulu değildir; bilgisayar yeniden başladıktan sonra bu betik çalıştırılır.
# Durdurmak için: .\db\db-baslat.ps1 -Durdur
#
# Veri kökü %USERPROFILE%\AvukatDosyaTakipVeri (AVUKAT_VERI_KOKU ile değiştirilebilir); app/ayarlar.py
# veri_koku() ile aynıdır. AppData bilerek kullanılmaz: paketli uygulamaların AppData yazmaları sanal
# klasöre yönlendirilir ve dışarıdan (Görev Zamanlayıcı, kendi terminaliniz) görünmez.

param([switch]$Durdur)

$bin = 'C:\Program Files\PostgreSQL\18\bin'
$kok = [Environment]::GetEnvironmentVariable('AVUKAT_VERI_KOKU', 'User')
if (-not $kok) { $kok = "$env:USERPROFILE\AvukatDosyaTakipVeri" }

if ($Durdur) {
    & "$bin\pg_ctl.exe" -D "$kok\pgdata" -w stop
} else {
    # pg_ctl, başlattığı sunucuya kendi çıktı kanalını devreder. Bu betik "| Out-Null" gibi bir boruyla
    # çağrılırsa sunucu boruyu açık tutar ve çağıran hiç bitmez (zamanlanmış yedek böyle asılı kalıyordu).
    # Bu yüzden pg_ctl kanalları bağlanmadan, ayrı bir süreç olarak başlatılır; yalnızca kendisi beklenir.
    # Sunucunun çıktısı zaten -l ile günlüğe gider.
    $bilgi = New-Object System.Diagnostics.ProcessStartInfo
    $bilgi.FileName = "$bin\pg_ctl.exe"
    $bilgi.Arguments = "-D `"$kok\pgdata`" -l `"$kok\postgres.log`" -w start"
    $bilgi.UseShellExecute = $false
    $bilgi.CreateNoWindow = $true
    $surec = [System.Diagnostics.Process]::Start($bilgi)
    $surec.WaitForExit()
    if ($surec.ExitCode -ne 0) { Write-Host "pg_ctl başarısız (çıkış $($surec.ExitCode)); ayrıntı: $kok\postgres.log" }
    & "$bin\pg_isready.exe" -h localhost -p 5432
}
