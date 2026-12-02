# Run with PowerShell, without Docker. Exercises the launcher state machine.
$ErrorActionPreference = 'Stop'
$root = Join-Path ([IO.Path]::GetTempPath()) ('cut-editor-test-' + [guid]::NewGuid())
$previousAppData = $env:LOCALAPPDATA
$env:LOCALAPPDATA = $root
try {
    . (Join-Path $PSScriptRoot 'cut-editor.ps1')
    [void](New-Item -ItemType Directory -Path $script:Versions -Force)
    $old = 'a' * 40
    $script:CandidateSha = 'b' * 40

    function Assert-Same($Actual, $Expected, [string]$Label) {
        if ($Actual -cne $Expected) { throw "Falhou: $Label | esperado=$Expected | obtido=$Actual" }
    }
    function Reset-Fixture {
        $script:events = @()
        $script:busy = $false
        $script:busyAfterBuild = $false
        $script:buildBroken = $false
        $script:broken = $false
        $script:topologyChanged = $false
        if (Test-Path -LiteralPath $script:PendingFile) { Remove-Item -LiteralPath $script:PendingFile }
        Write-Commit $script:CurrentFile $old
    }
    function Get-Topology([string]$Commit) {
        if ($script:topologyChanged -and $Commit -eq $script:CandidateSha) { return 'new-topology' }
        return 'existing-topology'
    }
    function Can-Switch([string]$Commit) {
        return (-not $script:busy -and -not ($script:busyAfterBuild -and $script:events.Count -gt 0))
    }
    function Compose([string]$Commit, [string[]]$Command) {
        Assert-Same $Command[0] 'build' 'only builds after gates'
        $script:events += "build:$Commit"
        if ($script:buildBroken) { throw 'image build failed' }
    }
    function Start-Version([string]$Commit, [string]$Pull) {
        $script:events += "start:${Commit}:$Pull"
        if ($script:broken -and $Commit -eq $script:CandidateSha) { throw 'unhealthy' }
    }

    Initialize-Env
    $settings = Get-Content -LiteralPath $script:DotEnv -Raw
    Initialize-Env
    Assert-Same (Get-Content -LiteralPath $script:DotEnv -Raw) $settings 'secrets preserved'
    if ($settings -notmatch '(?m)^BETTER_AUTH_SECRET=[a-f0-9]{64}\r?$') { throw 'secret format' }

    Reset-Fixture
    Switch-Version '' $script:CandidateSha
    Assert-Same (Read-Commit $script:CurrentFile) $script:CandidateSha 'initial healthy install'
    Assert-Same (Test-Path -LiteralPath $script:PendingFile) $false 'journal cleared'

    Reset-Fixture
    Switch-Version $old $script:CandidateSha
    Assert-Same (Read-Commit $script:CurrentFile) $script:CandidateSha 'commit changes only after healthy startup'

    Reset-Fixture
    $script:busy = $true
    Switch-Version $old $script:CandidateSha
    Assert-Same $script:events.Count 0 'busy defers without building or starting'
    Assert-Same (Read-Commit $script:CurrentFile) $old 'busy keeps old SHA'

    Reset-Fixture
    $script:busyAfterBuild = $true
    Switch-Version $old $script:CandidateSha
    Assert-Same ($script:events -join ',') "build:$script:CandidateSha" 'rechecks activity after building'
    Assert-Same (Read-Commit $script:CurrentFile) $old 'no switch after activity began'

    Reset-Fixture
    $script:buildBroken = $true
    try { Switch-Version $old $script:CandidateSha; throw 'no error' }
    catch { Assert-Same $_.Exception.Message 'image build failed' 'bad build stops before startup' }
    Assert-Same (Read-Commit $script:CurrentFile) $old 'bad build keeps old SHA'

    Reset-Fixture
    $script:broken = $true
    try { Switch-Version $old $script:CandidateSha; throw 'no error' }
    catch { Assert-Same $_.Exception.Message 'unhealthy' 'failed candidate not reported as installed' }
    Assert-Same ($script:events -join ',') "build:$script:CandidateSha,start:${script:CandidateSha}:missing,start:${old}:never" 'rollback uses old local images'
    Assert-Same (Read-Commit $script:CurrentFile) $old 'rollback retains SHA'
    Assert-Same (Test-Path -LiteralPath $script:PendingFile) $false 'rollback clears journal'

    Reset-Fixture
    $script:topologyChanged = $true
    try { Switch-Version $old $script:CandidateSha; throw 'no error' }
    catch {
        if ($_.Exception.Message -notlike 'A atualizacao altera armazenamento*') { throw }
    }
    Assert-Same $script:events.Count 0 'topology change does not touch Docker services'
    Write-Host 'Smoke do instalador Windows: 7 cenarios OK.'
} finally {
    $env:LOCALAPPDATA = $previousAppData
    Remove-Item -LiteralPath $root -Recurse -Force
}
