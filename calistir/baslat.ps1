# LawTrace'i tek komutla başlatır: veritabanı, API, belge işleme işçisi ve arayüz.
# Zaten çalışan parçaya dokunmaz; eksik olanları küçültülmüş ayrı pencerelerde açar ve tarayıcıyı açar.
#
#   .\calistir\baslat.ps1            # başlat
#   .\calistir\baslat.ps1 -Durdur    # API, işçi ve arayüzü durdurur (veritabanı açık kalır)
#   .\calistir\baslat.ps1 -Durdur -Veritabani   # veritabanını da durdurur
#
# Not: db-baslat.ps1 çıktısı bir boruya (|) verilmez; açılan veritabanı süreci boruyu açık tutar ve
# komut bitmez.

param([switch]$Durdur, [switch]$Veritabani)

$kok = Split-Path -Parent $PSScriptRoot
$pgBin = 'C:\Program Files\PostgreSQL\18\bin'
$veriKoku = [Environment]::GetEnvironmentVariable('AVUKAT_VERI_KOKU', 'User')
if (-not $veriKoku) { $veriKoku = "$env:USERPROFILE\AvukatDosyaTakipVeri" }
# Açılan pencerelerin süreç numaraları. Başlığa güvenilmez: npm çalışırken pencere başlığını değiştirir.
$pencereDosyasi = Join-Path $veriKoku 'calistir-pencereler.txt'

function Calisiyor([string]$kalip) {
    @(Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='node.exe'" |
        Where-Object { $_.CommandLine -match $kalip })
}

function Port([int]$no) {
    [bool](Get-NetTCPConnection -State Listen -LocalPort $no -ErrorAction SilentlyContinue)
}

$parcalar = @(
    @{ Ad = 'API';    Betik = 'api.ps1';    Kalip = 'uvicorn.+app\.main';  Hazir = { Port 8000 } },
    @{ Ad = 'İşçi';   Betik = 'isci.ps1';   Kalip = 'app\.belge\.isci';     Hazir = { (Calisiyor 'app\.belge\.isci').Count -gt 0 } },
    @{ Ad = 'Arayüz'; Betik = 'arayuz.ps1'; Kalip = 'next.+dev.+3000';      Hazir = { Port 3000 } }
)

function AgaciDurdur([int]$no) {
    # Süreci alt süreçleriyle birlikte kapatır (node ve venv python'u asıl işi alt süreçte yapar)
    & taskkill.exe /PID $no /T /F 2>&1 | Out-Null
}

if ($Durdur) {
    # 1. Bu betiğin açtığı pencereler, içlerinde çalışan her şeyle birlikte: önce kaydedilen numaralar,
    #    sonra (eski sürümün açtıkları için) başlık
    if (Test-Path $pencereDosyasi) {
        foreach ($no in Get-Content $pencereDosyasi) {
            if ($no -match '^\d+$' -and (Get-Process -Id $no -ErrorAction SilentlyContinue)) { AgaciDurdur ([int]$no) }
        }
        Remove-Item $pencereDosyasi -Force
    }
    foreach ($deneme in 1..3) {
        $pencereler = @(Get-Process powershell -ErrorAction SilentlyContinue |
            Where-Object { $_.MainWindowTitle -like 'LawTrace - *' })
        if (-not $pencereler) { break }
        foreach ($p in $pencereler) { AgaciDurdur $p.Id }
        Start-Sleep -Seconds 1
    }
    # 2. Başka yoldan (ör. elle açılmış terminalde) çalışanlar: portu dinleyenin üstündeki node/python ve işçi
    foreach ($port in 8000, 3000) {
        $dinleyen = (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue).OwningProcess |
            Select-Object -First 1
        if ($dinleyen) {
            $ust = Get-CimInstance Win32_Process -Filter "ProcessId=$((Get-CimInstance Win32_Process -Filter "ProcessId=$dinleyen").ParentProcessId)"
            AgaciDurdur $(if ($ust -and $ust.Name -in 'node.exe', 'python.exe') { $ust.ProcessId } else { $dinleyen })
        }
    }
    foreach ($s in Calisiyor 'app\.belge\.isci') { AgaciDurdur $s.ProcessId }
    Start-Sleep -Seconds 1
    foreach ($p in $parcalar) {
        Write-Host ("{0,-7} {1}" -f $p.Ad, $(if (& $p.Hazir) { "HÂLÂ ÇALIŞIYOR" } else { "kapalı" }))
    }
    if ($Veritabani) { & "$kok\db\db-baslat.ps1" -Durdur }
    return
}

# 1. Veritabanı
& "$pgBin\pg_isready.exe" -h localhost -p 5432 -q
if ($LASTEXITCODE -ne 0) {
    Write-Host "Veritabanı başlatılıyor..."
    & "$kok\db\db-baslat.ps1"
} else {
    Write-Host "Veritabanı  zaten çalışıyor"
}

# 2. API, işçi, arayüz
foreach ($p in $parcalar) {
    if (& $p.Hazir) {
        Write-Host ("{0,-11} zaten çalışıyor" -f $p.Ad)
        continue
    }
    $pencere = Start-Process powershell.exe -WindowStyle Minimized -PassThru -ArgumentList @(
        '-NoExit', '-NoProfile', '-ExecutionPolicy', 'Bypass',
        '-Command', "`$Host.UI.RawUI.WindowTitle = 'LawTrace - $($p.Ad)'; & '$kok\calistir\$($p.Betik)'")
    Add-Content -Path $pencereDosyasi -Value $pencere.Id
    Write-Host ("{0,-11} başlatıldı (küçültülmüş pencerede)" -f $p.Ad)
}

# 3. Arayüz hazır olunca tarayıcıyı aç
Write-Host "Arayüzün hazır olması bekleniyor..."
$hazir = $false
foreach ($i in 1..90) {
    try {
        if ((Invoke-WebRequest 'http://localhost:3000/giris' -UseBasicParsing -TimeoutSec 5).StatusCode -eq 200) {
            $hazir = $true; break
        }
    } catch { Start-Sleep -Seconds 2 }
}
if ($hazir) {
    Write-Host "Hazır: http://localhost:3000"
    Start-Process 'http://localhost:3000'
} else {
    Write-Host "Arayüz 3 dakikada açılmadı; 'LawTrace - Arayüz' penceresindeki hatayı kontrol edin."
}

# 4. Analiz için yerel model sunucusu
try {
    Invoke-WebRequest 'http://127.0.0.1:11434/api/tags' -UseBasicParsing -TimeoutSec 3 | Out-Null
    Write-Host "Ollama      çalışıyor (analiz kullanılabilir)"
} catch {
    Write-Host "Ollama      çalışmıyor: belge yükleme ve OCR çalışır, analiz başlamaz. Ollama'yı başlatın."
}
