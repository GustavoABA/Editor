[CmdletBinding()]
param([switch]$Background)

$ErrorActionPreference = 'Stop'
$script:Repo = 'GustavoABA/Editor'
$script:Project = 'cut-editor-windows'
$script:Services = @('web', 'local-ai', 'mcp-http', 'parakeet')
$script:EditorUrl = 'http://localhost:3100'
$script:HomeDir = Join-Path $env:LOCALAPPDATA 'CutEditor'
$script:DotEnv = Join-Path $script:HomeDir '.env'
$script:Versions = Join-Path $script:HomeDir 'versions'
$script:CurrentFile = Join-Path $script:HomeDir 'current.txt'
$script:PendingFile = Join-Path $script:HomeDir 'pending.txt'

function Valid-Commit([string]$Value) {
    if ($Value -cnotmatch '^[0-9a-f]{40}$') { throw 'SHA invalido.' }
    return $Value
}

function Read-Commit([string]$Path) {
    if (Test-Path -LiteralPath $Path) { return (Valid-Commit ([IO.File]::ReadAllText($Path).Trim())) }
}

function Write-Commit([string]$Path, [string]$Commit) {
    $tmp = "$Path.tmp"
    [IO.File]::WriteAllText($tmp, (Valid-Commit $Commit))
    if ([IO.File]::Exists($Path)) {
        $backup = "$Path.previous"
        [IO.File]::Replace($tmp, $Path, $backup)
        try { [IO.File]::Delete($backup) } catch [IO.IOException] { }
    }
    else { [IO.File]::Move($tmp, $Path) }
}

function New-Secret {
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return ([BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant())
}

function Initialize-Env {
    if (Test-Path -LiteralPath $script:DotEnv) { return }
    $settings = @(
        "BETTER_AUTH_SECRET=$(New-Secret)"
        "UPSTASH_REDIS_REST_TOKEN=$(New-Secret)"
        "OPENCUT_LAN_SYNC_TOKEN=$(New-Secret)"
        'NEXT_PUBLIC_SITE_URL=http://localhost:3100'
        'FREESOUND_CLIENT_ID=placeholder'
        'FREESOUND_API_KEY=placeholder'
    )
    [IO.File]::WriteAllLines($script:DotEnv, [string[]]$settings)
}

function Invoke-Docker([string[]]$Arguments, [switch]$Capture) {
    if ($Capture) { $output = & docker --context desktop-linux @Arguments }
    else { & docker --context desktop-linux @Arguments | Out-Host }
    if ($LASTEXITCODE -ne 0) {
        throw "Docker retornou erro ($LASTEXITCODE). Confira o Docker Desktop e o log."
    }
    if ($Capture) { return ($output -join "`n") }
}

function Assert-Docker {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        throw 'Instale o Docker Desktop e abra-o antes de executar o instalador.'
    }
    $os = Invoke-Docker -Arguments @('info','--format','{{.OSType}}') -Capture
    if ($os.Trim() -ne 'linux') { throw 'Use o Docker Desktop com containers Linux (WSL 2).' }
    $version = Invoke-Docker -Arguments @('compose','version','--short') -Capture
    if ($version -notmatch 'v?(\d+\.\d+\.\d+)' -or [version]$Matches[1] -lt [version]'2.24.4') {
        throw 'Atualize o Docker Desktop: este instalador precisa do Compose 2.24.4 ou posterior.'
    }
}

function Get-MainCommit {
    $data = Invoke-RestMethod -Uri "https://api.github.com/repos/$script:Repo/commits/main" `
        -Headers @{'User-Agent'='Cut-Editor-Windows'; 'Accept'='application/vnd.github+json'; 'Cache-Control'='no-cache'} -TimeoutSec 20
    return (Valid-Commit $data.sha)
}

function Get-VersionDir([string]$Commit) {
    return (Join-Path $script:Versions (Valid-Commit $Commit))
}

function Stage-Release([string]$Commit) {
    $ProgressPreference = 'SilentlyContinue'
    $dest = Get-VersionDir $Commit
    if (Test-Path -LiteralPath (Join-Path $dest 'cut-editor.windows.yml')) { return }
    $tmp = Join-Path $script:Versions ([guid]::NewGuid().ToString('N'))
    [void](New-Item -ItemType Directory -Path $tmp)
    try {
        $zip = Join-Path $tmp 'source.zip'
        $expanded = Join-Path $tmp 'expanded'
        Invoke-WebRequest -UseBasicParsing -Uri "https://codeload.github.com/$script:Repo/zip/$Commit" -OutFile $zip -TimeoutSec 180
        Expand-Archive -LiteralPath $zip -DestinationPath $expanded
        $src = Join-Path $expanded "Editor-$Commit"
        if (-not (Test-Path -LiteralPath (Join-Path $src 'docker-compose.yml') -PathType Leaf)) {
            throw 'Pacote do GitHub incompleto.'
        }
        $yaml = @('services:')
        foreach ($service in $script:Services) {
            $yaml += "  ${service}:"
            $yaml += "    image: cut-editor-windows-${service}:${Commit}"
            if ($service -eq 'web') { $yaml += '    ports: !override ["127.0.0.1:3100:3000"]' }
            if ($service -eq 'mcp-http') { $yaml += '    ports: !override ["127.0.0.1:3101:3101"]' }
        }
        $yaml += @('networks:', '  default:', '    name: cut-editor-windows-network')
        [IO.File]::WriteAllLines((Join-Path $src 'cut-editor.windows.yml'), [string[]]$yaml)
        Move-Item -LiteralPath $src -Destination $dest
    } finally {
        Remove-Item -LiteralPath $tmp -Recurse -Force
    }
}

function Compose([string]$Commit, [string[]]$Command, [switch]$Capture) {
    $dir = Get-VersionDir $Commit
    $args = @('compose','--project-name',$script:Project,'--project-directory',$dir,
        '--env-file',$script:DotEnv,'-f',(Join-Path $dir 'docker-compose.yml'),
        '-f',(Join-Path $dir 'cut-editor.windows.yml')) + $Command
    Invoke-Docker -Arguments $args -Capture:$Capture
}

function Get-Topology([string]$Commit) {
    $cfg = Compose $Commit @('config','--format','json') -Capture | ConvertFrom-Json
    # Lock data infrastructure and persisted mounts. Schema-changing upgrades
    # need a maintenance/backup plan; a container rollback is not a DB restore.
    $persistent = [ordered]@{}
    foreach ($service in @('db','redis','serverless-redis-http')) {
        $persistent[$service] = $cfg.services.$service
    }
    $persistent['volumes'] = $cfg.volumes
    $dir = Get-VersionDir $Commit
    foreach ($migrationPath in @('apps/web/migrations','apps/web/src/services/storage/migrations')) {
        $path = Join-Path $dir $migrationPath
        $files = [ordered]@{}
        if (Test-Path -LiteralPath $path) {
            foreach ($file in (Get-ChildItem -LiteralPath $path -Recurse -File | Sort-Object FullName)) {
                $relative = $file.FullName.Substring($path.Length + 1).Replace('\', '/')
                $files[$relative] = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
            }
        }
        $persistent[$migrationPath] = $files
    }
    foreach ($service in $script:Services) {
        $def = $cfg.services.$service
        if (-not $def.build -or $def.image -cne "cut-editor-windows-${service}:${Commit}") {
            throw "O pacote nao tem uma imagem local fixa para $service."
        }
        $persistent["mounts/$service"] = @($def.volumes | Where-Object { $_ -and $_.type -eq 'volume' })
    }
    return ($persistent | ConvertTo-Json -Depth 30 -Compress)
}

function Is-Running([string]$Commit) {
    return [bool](Compose $Commit @('ps','--status','running','-q','web') -Capture)
}

function Can-Switch([string]$Commit) {
    if (-not (Is-Running $Commit)) { return $true }
    # The token is read inside the active container, never logged or sent outside localhost.
    $code = @'
const t=process.env.OPENCUT_AUTOMATION_TOKEN;
if(!t) process.exit(1);
fetch('http://127.0.0.1:3000/api/updates/status',{
  headers:{Authorization:'Bearer '+t},signal:AbortSignal.timeout(8000)
}).then(async r=>{
  if(!r.ok) process.exit(1);
  const a=(await r.json()).activity;
  console.log(a?.state==='no-observed-activity'&&a.recentSessions===0&&a.activeRenders===0?'idle':'busy');
}).catch(()=>process.exit(1));
'@
    try { return ((Compose $Commit @('exec','-T','web','node','-e',$code) -Capture).Trim() -ceq 'idle') }
    catch { return $false }
}

function Start-Version([string]$Commit, [string]$Pull) {
    Compose $Commit (@('up','-d','--no-build','--pull',$Pull,'--wait','--wait-timeout','420') + $script:Services)
    $health = Invoke-WebRequest -UseBasicParsing -Uri "$script:EditorUrl/api/health" -TimeoutSec 10
    if ($health.StatusCode -ne 200) { throw 'O Cut Editor nao passou na verificacao de saude.' }
}

function Open-Current([string]$Commit) {
    if (-not (Is-Running $Commit)) { Start-Version $Commit 'missing' }
}

function Switch-Version([string]$Current, [string]$Target) {
    $next = Get-Topology $Target
    if ($Current) {
        if ($next -cne (Get-Topology $Current)) {
            throw 'A atualizacao altera armazenamento ou infraestrutura. Faca backup e siga a migracao do repositorio.'
        }
        if (-not (Can-Switch $Current)) { Write-Host 'Atualizacao adiada: o Editor esta em uso.'; return }
    }
    Write-Host "Preparando o Cut Editor $($Target.Substring(0, 7))..."
    Compose $Target (@('build') + $script:Services)
    if ($Current -and -not (Can-Switch $Current)) {
        Write-Host 'Atualizacao pronta; sera aplicada quando o Editor estiver sem atividade.'
        return
    }
    Write-Commit $script:PendingFile $Target
    try {
        Start-Version $Target 'missing'
        Write-Commit $script:CurrentFile $Target
    } catch {
        if ($Current) {
            Write-Warning 'Falha ao iniciar a nova versao. Restaurando os containers anteriores.'
            Start-Version $Current 'never'
            Remove-Item -LiteralPath $script:PendingFile
        }
        throw
    }
    Remove-Item -LiteralPath $script:PendingFile
}

function Install-Launcher {
    $stable = Join-Path $script:HomeDir 'cut-editor.ps1'
    if ($PSCommandPath -ne $stable) { Copy-Item -LiteralPath $PSCommandPath -Destination $stable -Force }
    $shell = New-Object -ComObject WScript.Shell
    $desktop = [Environment]::GetFolderPath('DesktopDirectory')
    $ps = Join-Path $PSHOME 'powershell.exe'
    $arguments = "-NoLogo -NoProfile -ExecutionPolicy Bypass -File `"$stable`""
    $shortcut = $shell.CreateShortcut((Join-Path $desktop 'Cut Editor.lnk'))
    $shortcut.TargetPath = $ps
    $shortcut.Arguments = $arguments
    $shortcut.WorkingDirectory = $script:HomeDir
    $shortcut.Save()

    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $name = "CutEditor-Atualizacoes-$($identity.User.Value)"
    $action = New-ScheduledTaskAction -Execute $ps -Argument "-WindowStyle Hidden $arguments -Background"
    $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(15) -RepetitionInterval (New-TimeSpan -Minutes 15)
    $principal = New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 2) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    if (-not (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue)) {
        [void](Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Principal $principal -Settings $settings)
    }
}

function Invoke-Launcher {
    [void](New-Item -ItemType Directory -Path $script:Versions -Force)
    try {
        $lock = [IO.File]::Open((Join-Path $script:HomeDir 'launcher.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    } catch [IO.IOException] {
        if (-not $Background) { Write-Host 'Outra instancia do instalador esta em andamento. Tente de novo em instantes.' }
        return
    }
    try {
        Assert-Docker
        $current = Read-Commit $script:CurrentFile
        $pending = Read-Commit $script:PendingFile
        if ($pending -and $current) {
            if ($pending -ne $current) { Start-Version $current 'never' }
            Remove-Item -LiteralPath $script:PendingFile
        }
        if ($Background -and (-not $current -or -not (Is-Running $current))) { return }
        if (-not $current -and -not $pending) {
            $owner = Invoke-Docker -Arguments @('ps','--filter','publish=3100','-q') -Capture
            if ($owner) { throw 'Ja existe outro container na porta 3100. Esta instalacao nao importa nem substitui o stack existente.' }
        }
        Initialize-Env
        try {
            $target = Get-MainCommit
            if ($target -ne $current) {
                Stage-Release $target
                Switch-Version $current $target
            }
        } catch {
            if (-not $current -or $Background -or (Test-Path -LiteralPath $script:PendingFile)) { throw }
            Write-Warning "Atualizacao nao aplicada; mantendo a versao anterior. $($_.Exception.Message)"
        }
        if (-not $Background) {
            $installed = Read-Commit $script:CurrentFile
            if (-not $installed) { throw 'Nenhuma versao do Cut Editor foi instalada.' }
            Open-Current $installed
            try { Install-Launcher } catch { Write-Warning "Nao foi possivel criar o atalho ou agendar atualizacoes: $($_.Exception.Message)" }
            Start-Process $script:EditorUrl
        }
    } finally { $lock.Dispose() }
}

# Dot-sourcing exposes the functions to the isolated launcher smoke test.
if ($MyInvocation.InvocationName -ne '.') {
    try {
        if ($Background) {
            $log = Join-Path $script:HomeDir 'update.log'
            Start-Transcript -LiteralPath $log -Force | Out-Null
        }
        Invoke-Launcher
    } catch {
        Write-Host $_.Exception.Message -ForegroundColor Red
        exit 1
    } finally {
        if ($Background) { Stop-Transcript -ErrorAction SilentlyContinue | Out-Null }
    }
}
