<#
    Live demo for the SEN4015 presentation.

    Run it from the project root:

        .\presentation\demo.ps1

    Press Enter to move to the next step, so you stay in control while you talk.
    Ctrl+C stops. To run one step only:   .\presentation\demo.ps1 -Only 3
    To rehearse without the pauses:       .\presentation\demo.ps1 -NoPause

    It uses .venv itself, so the virtual environment does not have to be active.
#>

param(
    [int]$Only = 0,
    [switch]$NoPause
)

$env:PYTHONIOENCODING = 'utf-8'
$root = Resolve-Path (Join-Path $PSScriptRoot '..')
$python = Join-Path $root '.venv\Scripts\python.exe'

if (-not (Test-Path $python)) {
    Write-Host ''
    Write-Host '  The virtual environment is missing.' -ForegroundColor Red
    Write-Host '  Set it up once with:' -ForegroundColor Red
    Write-Host '      python -m venv .venv'
    Write-Host '      .venv\Scripts\python -m pip install -r requirements.txt'
    Write-Host ''
    exit 1
}

$steps = @(
    @{ Title = 'The bug, in one command'
       Say   = @('Left: a T.C. Kimlik No with one wrong digit - both sides reject it.',
                 'Right: an IBAN that python-stdnum accepts and the standard does not.')
       Args  = @('-m', 'stdnum_vv', 'check', '17291716061', 'TRLY0006100519786457841326') },

    @{ Title = 'Every defect we found, reproduced live'
       Say   = @('Each line runs the real call against the installed library',
                 'and prints what it actually does, right now.')
       Args  = @('-m', 'stdnum_vv', 'incidents') },

    @{ Title = 'The test suite'
       Say   = @('233 pass. The 12 xfail are the open defects - each one is',
                 'written to pass the day the library is fixed.')
       Args  = @('-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-m', 'not analysis') },

    @{ Title = 'Our own mutation engine'
       Say   = @('It breaks the VKN module 36 different ways and reruns the',
                 'tests against every one of them.')
       Args  = @('-m', 'stdnum_vv', 'mutate', '--module', 'stdnum.tr.vkn', '--select', 'functional',
                 '--report', (Join-Path $env:TEMP 'demo_mutation.md')) },

    @{ Title = 'Do the checksums catch real typing mistakes?'
       Say   = @('Every single-digit typo and every swap of two neighbours,',
                 'measured. The T.C. Kimlik No misses about one swap in ten.')
       Args  = @('-m', 'stdnum_vv', 'analyze', '--sample', '1000') }
)

function Write-Rule {
    Write-Host ('-' * 78) -ForegroundColor DarkGray
}

Set-Location $root
Write-Host ''
Write-Host '  stdnum-vv - live demo' -ForegroundColor Cyan
Write-Host "  $root" -ForegroundColor DarkGray

for ($i = 0; $i -lt $steps.Count; $i++) {
    $n = $i + 1
    if ($Only -ne 0 -and $Only -ne $n) { continue }
    $step = $steps[$i]

    Write-Host ''
    Write-Rule
    Write-Host ("  {0}. {1}" -f $n, $step.Title) -ForegroundColor Cyan
    foreach ($line in $step.Say) { Write-Host ("     {0}" -f $line) -ForegroundColor DarkGray }
    Write-Rule
    Write-Host ''
    # quote the arguments that contain spaces, so the line can be copied and run
    $shown = ($step.Args | ForEach-Object {
        if ($_ -match '\s') { '"' + $_ + '"' } else { $_ }
    }) -join ' '
    Write-Host ("  > python {0}" -f $shown) -ForegroundColor Yellow
    Write-Host ''

    if (-not $NoPause) {
        Read-Host ("  [Enter] to run step {0}" -f $n) | Out-Null
        Write-Host ''
    }

    & $python $step.Args
    Write-Host ''

    $isLast = ($n -eq $steps.Count) -or ($Only -ne 0)
    if (-not $isLast -and -not $NoPause) {
        # Name the step that comes next, so during the talk it is obvious that
        # step 1 is finished and this prompt is the place to stop.
        Read-Host ("  [Enter] for step {0} of {1}" -f ($n + 1), $steps.Count) | Out-Null
    }
}

Write-Host ''
Write-Host '  Done. Everything above also runs in GitHub Actions on Ubuntu and Windows.' -ForegroundColor Cyan
Write-Host '  github.com/keremgurcan/stdnum-vv' -ForegroundColor DarkGray
Write-Host ''

exit 0
