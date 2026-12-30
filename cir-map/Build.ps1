param(
    [string]$JavaHome = $env:JAVA_HOME,
    [string]$Client = $env:CIR_CLIENT,
    [string]$Libraries = $env:CIR_LIBRARIES,
    [switch]$Test
)
$ErrorActionPreference = 'Stop'
$env:CIR_CLIENT = (Resolve-Path -LiteralPath $Client).Path
$jdk = Join-Path $JavaHome 'bin'
$loader = Join-Path $Libraries 'net\neoforged\fancymodloader\loader\4.0.45\loader-4.0.45.jar'
$distApi = Join-Path $Libraries 'net\neoforged\mergetool\2.0.0\mergetool-2.0.0-api.jar'
function Test-CirBuildExit { if ($LASTEXITCODE -ne 0) { throw "Build failed with exit code $LASTEXITCODE" } }
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $env:PYTHONPATH = (Get-Location).Path
    & "$jdk\javac.exe" -proc:none --release 21 -cp "bluemap-5.7-neoforge.jar;bm57-cli.jar" -d cir-map/classes-r1 cir-map/CirConnected.java cir-map/TrackCurves.java cir-map/ConnectedMachines.java cir-map/JoinedSurface.java cir-map/PanelRenderer.java cir-map/VanillaGlass.java cir-map/AeCable.java cir-map/Camouflage.java cir-map/MimicSurface.java cir-map/Frogport.java
    Test-CirBuildExit
    & "$jdk\javac.exe" -proc:none --release 21 -cp "cir-map/classes-r1;$loader;$distApi;bluemap-5.7-neoforge.jar" -d cir-map/neo-classes cir-map/BluemapCreate.java
    Test-CirBuildExit
    foreach ($script in 'build','package_map','wrap','extensions') {
        python -X utf8 -B "cir-map/$script.py"
        Test-CirBuildExit
    }
    if ($Test) {
        foreach ($pair in 'addon:base','neo:base','addon:extensions','addon:scene','addon:ae','neo:ae','addon:mimic','neo:mimic') {
            $mode,$suite=$pair.Split(':')
            $env:CIR_TEST_MODE=$mode
            $env:CIR_SUITE=$suite
            $dir="cir-map/test-$mode"
            if ($suite -ne 'base') { $dir+="-$suite" }
            $generator=if ($suite -eq 'scene') {'fixture'} elseif ($suite -eq 'mimic') {'mimic_scene'} elseif ($suite -eq 'ae') {'ae_scene'} else {'smoke'}
            python -X utf8 -B "cir-map/$generator.py"
            Test-CirBuildExit
            Push-Location $dir
            try {
                $common=@('-c','conf','-r','-f','-m','overworld','-n','mods','-v','1.21.1')
                if ($mode -eq 'neo') {
                    & "$jdk\java.exe" -XX:ActiveProcessorCount=3 -Xmx1152m -cp "../../bm57-cli.jar;mods/bluemap-create-1.0.0-neoforge-1.21.1.jar" ../EntryTest.java @common
                } else {
                    & "$jdk\java.exe" -XX:ActiveProcessorCount=3 -Xmx1152m -jar ../../bm57-cli.jar @common
                }
                Test-CirBuildExit
            } finally { Pop-Location }
            if ($suite -notin @('scene','ae','mimic')) {
                python -X utf8 -B cir-map/smoke.py check
                Test-CirBuildExit
            }
        }
        python -X utf8 -B cir-map/check_ae.py
        Test-CirBuildExit
        python -X utf8 -B cir-map/check_mimic.py
        Test-CirBuildExit
        python -X utf8 -B cir-map/verify.py
        Test-CirBuildExit
    }
} finally { Pop-Location }
