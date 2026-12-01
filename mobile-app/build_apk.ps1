$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$AppDir = $PSScriptRoot
$Sdk = Join-Path $env:LOCALAPPDATA "Android\Sdk"
$BuildTools = Join-Path $Sdk "build-tools\34.0.0"
$AndroidJar = Join-Path $Sdk "platforms\android-34\android.jar"

$Jdk = "C:\Program Files\Java\jdk-18.0.2.1"
$env:JAVA_HOME = $Jdk
$env:PATH = "$Jdk\bin;$env:PATH"

$OutDir = Join-Path $AppDir "build"
$DistDir = Join-Path $Root "dist"
New-Item -ItemType Directory -Force -Path $OutDir, "$OutDir\res_flat", "$OutDir\gen", "$OutDir\classes", "$OutDir\dex", $DistDir | Out-Null

# 1. Stage web assets into mobile-app/assets
$AssetsStage = Join-Path $AppDir "assets"
New-Item -ItemType Directory -Force -Path "$AssetsStage\assets" | Out-Null
Copy-Item (Join-Path $Root "index.html") "$AssetsStage\index.html" -Force
if (Test-Path (Join-Path $Root "assets\guide-workflow.jpg")) {
    Copy-Item (Join-Path $Root "assets\guide-workflow.jpg") "$AssetsStage\assets\guide-workflow.jpg" -Force
}

# 2. Compile Android resources with aapt2
$Aapt2 = Join-Path $BuildTools "aapt2.exe"
& $Aapt2 compile --dir (Join-Path $AppDir "res") -o "$OutDir\res.zip"
if ($LASTEXITCODE -ne 0) { throw "aapt2 compile failed" }

$UnsignedApk = Join-Path $OutDir "unsigned.apk"
& $Aapt2 link "$OutDir\res.zip" `
    -I $AndroidJar `
    --manifest (Join-Path $AppDir "AndroidManifest.xml") `
    --java "$OutDir\gen" `
    -A $AssetsStage `
    -o $UnsignedApk `
    --auto-add-overlay
if ($LASTEXITCODE -ne 0) { throw "aapt2 link failed" }

# 3. Compile Java sources
$JavaFiles = @(
    (Join-Path $AppDir "src\com\reazul94\attendx\MainActivity.java"),
    (Join-Path $AppDir "src\com\reazul94\attendx\ApkFileProvider.java"),
    (Join-Path $OutDir "gen\com\reazul94\attendx\R.java")
)
& "$Jdk\bin\javac.exe" --release 11 -classpath $AndroidJar -d "$OutDir\classes" @JavaFiles
if ($LASTEXITCODE -ne 0) { throw "javac failed" }

# 4. Dex with d8
$ClassFiles = Get-ChildItem -Path "$OutDir\classes" -Recurse -Filter "*.class" | ForEach-Object { $_.FullName }
& (Join-Path $BuildTools "d8.bat") --lib $AndroidJar --output "$OutDir\dex" @ClassFiles
if ($LASTEXITCODE -ne 0) { throw "d8 failed" }

# 5. Add classes.dex into APK
$DexWorkApk = Join-Path $OutDir "with_dex.apk"
Copy-Item $UnsignedApk $DexWorkApk -Force
& "$Jdk\bin\jar.exe" uf $DexWorkApk -C "$OutDir\dex" classes.dex
if ($LASTEXITCODE -ne 0) { throw "jar uf failed" }

# 6. Zipalign
$AlignedApk = Join-Path $OutDir "aligned.apk"
if (Test-Path $AlignedApk) { Remove-Item $AlignedApk -Force }
& (Join-Path $BuildTools "zipalign.exe") -p -f 4 $DexWorkApk $AlignedApk
if ($LASTEXITCODE -ne 0) { throw "zipalign failed" }

# 7. Generate keystore if needed and sign APK
$Keystore = Join-Path $AppDir "attendx.keystore"
if (-not (Test-Path $Keystore)) {
    & "$Jdk\bin\keytool.exe" -genkeypair -v -keystore $Keystore -alias attendx -keyalg RSA -keysize 2048 -validity 10000 -storepass attendx123 -keypass attendx123 -dname "CN=AttendX, OU=Personal, O=Reazul94, L=Dhaka, C=BD"
}

$FinalApk = Join-Path $DistDir "AttendX.apk"
& (Join-Path $BuildTools "apksigner.bat") sign --ks $Keystore --ks-key-alias attendx --ks-pass pass:attendx123 --key-pass pass:attendx123 --out $FinalApk $AlignedApk
if ($LASTEXITCODE -ne 0) { throw "apksigner failed" }

& (Join-Path $BuildTools "apksigner.bat") verify --print-certs $FinalApk
Write-Host "SUCCESS: Built signed APK at $FinalApk"
