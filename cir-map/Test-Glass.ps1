param([string]$JavaHome=$env:JAVA_HOME,[string]$Client=$env:CIR_CLIENT,[switch]$WithFusion)
$ErrorActionPreference='Stop'
$env:CIR_CLIENT=(Resolve-Path -LiteralPath $Client).Path
Push-Location $PSScriptRoot
try {
    $env:PYTHONPATH=(Resolve-Path -LiteralPath ..).Path
    $tests=@('addon:glass','neo:glass')
    if($WithFusion){$tests+='addon:glassfusion'}
    foreach($pair in $tests){
        $mode,$suite=$pair.Split(':')
        $env:CIR_TEST_MODE=$mode
        $env:CIR_SUITE=$suite
        python -X utf8 -B glass_scene.py
        if($LASTEXITCODE -ne 0){throw "Cannot prepare $pair"}
        Push-Location "test-$mode-$suite"
        try {
            $common=@('-c','conf','-r','-f','-m','overworld','-n','mods','-v','1.21.1')
            $opts=@('-XX:ActiveProcessorCount=3','-Xmx1400m')
            if($mode -eq 'neo'){
                & "$JavaHome\bin\java.exe" @opts -cp "../../bm57-cli.jar;mods/bluemap-create-1.0.0-neoforge-1.21.1.jar" ../EntryTest.java @common
            }else{
                & "$JavaHome\bin\java.exe" @opts -jar ../../bm57-cli.jar @common
            }
            if($LASTEXITCODE -ne 0){throw "Cannot render $pair"}
        }finally{Pop-Location}
    }
    if($WithFusion){python -X utf8 -B check_glass.py --with-fusion}
    else{python -X utf8 -B check_glass.py}
    if($LASTEXITCODE -ne 0){throw "Glass regression failed"}
}finally{Pop-Location}
