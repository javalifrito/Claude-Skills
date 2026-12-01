# javali-skills installer (Windows PowerShell). Never needs admin, never deletes anything.
#   irm https://raw.githubusercontent.com/javalifrito/javali-skills/main/install.ps1 | iex
# To pass options, download first:  .\install.ps1 -Yes -Dir C:\skills -Ref v1.0.0
param(
  [switch]$Yes,
  [string]$Dir = $(if ($env:JAVALI_SKILLS_DIR) { $env:JAVALI_SKILLS_DIR } else { Join-Path $HOME 'Projects\javali-skills' }),
  [string]$Ref = ''
)
$ErrorActionPreference = 'Stop'
$RepoUrl = 'https://github.com/javalifrito/javali-skills'
if ($Ref -and $Ref -notmatch '^[A-Za-z0-9._][A-Za-z0-9._/-]*$') { throw '-Ref must be a tag or commit (letters, digits, . _ / -).' }

function Find-Python {
  if (Get-Command py -ErrorAction SilentlyContinue) { return @('py', '-3') }
  if (Get-Command python3 -ErrorAction SilentlyContinue) { return @('python3') }
  if (Get-Command python -ErrorAction SilentlyContinue) { return @('python') }
  throw 'Python 3 is required (https://www.python.org/downloads/).'
}
$Py = Find-Python
function Run-Py([string[]]$PyArgs) {
  $exe = $Py[0]
  $pre = @()
  if ($Py.Count -gt 1) { $pre = $Py[1..($Py.Count - 1)] }
  & $exe @pre @PyArgs
  if ($LASTEXITCODE -ne 0) { throw "python exited with code $LASTEXITCODE" }
}

if (Get-Command git -ErrorAction SilentlyContinue) {
  if (Test-Path (Join-Path $Dir '.git')) {
    Write-Host "Updating $Dir"
    git -C $Dir fetch --tags --quiet origin
    if ($Ref) {
      git -C $Dir checkout --quiet $Ref --
    } else {
      # An earlier -Ref leaves a detached HEAD; return to main before pulling.
      git -C $Dir symbolic-ref -q HEAD *> $null
      if ($LASTEXITCODE -ne 0) { git -C $Dir checkout --quiet main -- }
      git -C $Dir pull --ff-only --quiet
    }
  } elseif ((Test-Path $Dir) -and (Get-ChildItem $Dir -Force | Select-Object -First 1)) {
    throw "$Dir exists and is not a javali-skills clone. Use -Dir to pick another folder."
  } else {
    Write-Host "Cloning into $Dir"
    New-Item -ItemType Directory -Force -Path (Split-Path $Dir -Parent) | Out-Null
    git clone --quiet -- $RepoUrl $Dir
    if ($Ref) { git -C $Dir checkout --quiet $Ref -- }
  }
} else {
  if ((Test-Path $Dir) -and (Get-ChildItem $Dir -Force | Select-Object -First 1)) {
    throw "$Dir exists and is not empty. Use -Dir to pick a new or empty folder."
  }
  $base = if ($Ref) { "$RepoUrl/releases/download/$Ref" } else { "$RepoUrl/releases/latest/download" }
  Write-Host "git not found; downloading $base/javali-skills-full.zip"
  $tmp = Join-Path ([IO.Path]::GetTempPath()) ("javali-" + [guid]::NewGuid())
  New-Item -ItemType Directory -Path $tmp | Out-Null
  $zip = Join-Path $tmp 'full.zip'
  $sums = Join-Path $tmp 'SHA256SUMS.txt'
  try {
    Invoke-WebRequest -Uri "$base/javali-skills-full.zip" -OutFile $zip
    Invoke-WebRequest -Uri "$base/SHA256SUMS.txt" -OutFile $sums
    $want = $null
    foreach ($line in Get-Content $sums) {
      $parts = $line -split '\s+'
      if ($parts.Count -ge 2 -and $parts[1] -eq 'javali-skills-full.zip') { $want = $parts[0].ToLower() }
    }
    if (-not $want) { throw 'javali-skills-full.zip is not listed in SHA256SUMS.txt.' }
    $got = (Get-FileHash -Algorithm SHA256 -Path $zip).Hash.ToLower()
    if ($want -ne $got) { throw "checksum mismatch (expected $want, got $got). Nothing was unpacked." }
    Write-Host "Checksum OK ($got)"
    New-Item -ItemType Directory -Force -Path $Dir | Out-Null
    Expand-Archive -Path $zip -DestinationPath $Dir
  } finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
  }
}

$Sync = Join-Path $Dir 'tools\sync_skills.py'
if (-not (Test-Path $Sync)) { throw "tools\sync_skills.py not found in $Dir." }

Write-Host ''
Write-Host 'Dry run (nothing is changed yet):'
Run-Py @($Sync, '--dry-run')

$apply = $false
if ($Yes) {
  $apply = $true
} elseif ($Host.Name -eq 'ConsoleHost') {
  $answer = Read-Host 'Apply? [y/N]'
  if ($answer -match '^(y|yes)$') { $apply = $true }
} else {
  Write-Host 'No terminal to ask on, so nothing was applied. To apply, run:'
  Write-Host "  py -3 `"$Sync`""
}

if ($apply) {
  Run-Py @($Sync)
  Write-Host ''
  Write-Host 'Done. Restart your LLM tool so it rescans its skills.'
}

Write-Host ''
Write-Host 'Next step: open your LLM tool in your vault folder and say:'
Write-Host '  run the ai-starting-setup skill'
Write-Host 'Or run the check directly:'
Write-Host "  py -3 `"$(Join-Path $Dir 'skills\ai-starting-setup\scripts\brain_setup.py')`" check"
