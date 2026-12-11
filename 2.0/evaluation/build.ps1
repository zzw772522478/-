param(
    [Parameter(Mandatory=$true)][string]$Bot,
    [string]$Compiler="g++",
    [string]$Output=$Bot,
    [string[]]$Define=@()
)
$ErrorActionPreference="Stop"
$here=$PSScriptRoot
$bots=Split-Path -Parent $here
if (!(Test-Path -LiteralPath (Join-Path $bots "$Bot/strategy.hpp"))) {
    $bots=Join-Path $here "../../player-kit/bots"
}
if (!(Test-Path -LiteralPath (Join-Path $bots "$Bot/strategy.hpp"))) {throw "Unknown bot"}
$out=Join-Path $here "build"
New-Item -ItemType Directory -Force $out | Out-Null
$flags=@("-std=c++17","-O2","-DNDEBUG") + @($Define | ForEach-Object { "-D$_" })
$flags+=@("-I$here","-I$bots/$Bot","$here/main.cpp","-o","$out/$Output.exe")
if ([IO.Path]::GetFileName($Compiler) -eq "zig.exe") { & $Compiler c++ @flags } else { & $Compiler @flags }
exit $LASTEXITCODE
