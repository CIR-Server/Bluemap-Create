param([string]$JavaHome=$env:JAVA_HOME,[string]$Client=$env:CIR_CLIENT,[switch]$NoCheck)
$ErrorActionPreference='Stop'
$env:CIR_CLIENT=(Resolve-Path -LiteralPath $Client).Path
Push-Location $PSScriptRoot
try {
    $env:PYTHONPATH=(Resolve-Path -LiteralPath ..).Path
    foreach($pair in 'addon:joined','neo:joined','addon:modded','addon:catalog'){
        $mode,$suite=$pair.Split(':')
        $env:CIR_TEST_MODE=$mode
        $env:CIR_SUITE=$suite
        $generator=if($suite -eq 'joined'){'joined'}else{'smoke'}
        python -X utf8 -B "$generator.py"
        if($LASTEXITCODE -ne 0){throw "Cannot prepare $pair"}
        Push-Location "test-$mode-$suite"
        try{
            $common=@('-c','conf','-r','-f','-m','overworld','-n','mods','-v','1.21.1')
            $opts=@('-XX:ActiveProcessorCount=3','-Xmx2304m')
            if($mode -eq 'neo'){
                & "$JavaHome\bin\java.exe" @opts -cp "../../bm57-cli.jar;mods/bluemap-create-1.0.0-neoforge-1.21.1.jar" ../EntryTest.java @common
            }else{
                & "$JavaHome\bin\java.exe" @opts -jar ../../bm57-cli.jar @common
            }
            if($LASTEXITCODE -ne 0){throw "Cannot render $pair"}
        }finally{Pop-Location}
        if($suite -ne 'joined'){
            python -X utf8 -B smoke.py check
            if($LASTEXITCODE -ne 0){throw "Cannot inspect $pair"}
        }
    }
    if(!$NoCheck){
        python -X utf8 -B check_joined.py
        if($LASTEXITCODE -ne 0){throw "Joined regression failed"}
    }
}finally{Pop-Location}
