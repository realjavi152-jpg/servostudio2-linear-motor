param(
  [ValidateSet('status','read','write','apply','setup','zero','move','save')]
  [string]$Action = 'status',
  [string]$Port = 'COM4',
  [string]$Name = '',
  [string]$Value = '',
  [double]$Dist = 0,
  [double]$Vel = 50,
  [double]$Acc = 1000,
  [double]$Dec = 1000,
  [int]$TimeoutSec = 180
)

# Servotronix CDHD / ServoStudio2 serial ASCII helper (zero dependency, .NET SerialPort)
# Usage examples:
#   powershell -NoProfile -ExecutionPolicy Bypass -File drive_cli.ps1 -Action status
#   ... -Action read  -Name MPHASE
#   ... -Action write -Name VLIM -Value 1000
#   ... -Action apply
#   ... -Action setup
#   ... -Action zero
#   ... -Action move -Dist 100 -Vel 50 -Acc 1000 -Dec 1000

$ErrorActionPreference = "Stop"
$sp = New-Object System.IO.Ports.SerialPort($Port, 115200, [System.IO.Ports.Parity]::None, 8, [System.IO.Ports.StopBits]::One)
$sp.ReadTimeout = 1000
$sp.WriteTimeout = 1000

function Q {
  param([string]$Cmd, [int]$Delay = 550)
  $sp.DiscardInBuffer()
  Start-Sleep -Milliseconds 90
  $bytes = [System.Text.Encoding]::ASCII.GetBytes($Cmd + "`r`n")
  $sp.Write($bytes, 0, $bytes.Length)
  Start-Sleep -Milliseconds $Delay
  $raw = $sp.ReadExisting()
  $clean = ($raw -replace "[^\x20-\x7E]", " ").Replace("-->", "")
  return ($clean -replace "\s+", " ").Trim()
}

function Get-Num {
  param([string]$Text)
  $n = 0.0
  $s = ($Text -replace "[^0-9\.\-]", "")
  [void][double]::TryParse($s, [ref]$n)
  return $n
}

try {
  $sp.Open()
  Start-Sleep -Milliseconds 300
  $sp.DiscardInBuffer()

  switch ($Action) {

    'status' {
      $keys = @('MOTORTYPE','COMMODE','OPMODE','SWEN','ACTIVE','MPITCH','MPOLES','ML','MR','MMASS','MKF','MICONT','MIPEAK','MSPEED','VLIM','VMAX','ILIM','IMAX','FEEDBACKTYPE','MENCTYPE','MENCRES','UNITSLINPOS','PEMAX','PEINPOS','HOMETYPE','HOMESTATE','THERMODE','MPHASE','MFBDIR','MENCZPOS','DIR','PFB','PE','INPOS','V','T','FLT')
      foreach ($k in $keys) { Write-Output ("{0,-13} : {1}" -f $k, (Q $k 400)) }
    }

    'read' {
      if (-not $Name) { throw "-Name required" }
      Write-Output (Q $Name)
    }

    'write' {
      if (-not $Name -or -not $Value) { throw "-Name and -Value required" }
      $r = Q "$Name $Value"
      Write-Output ("write => " + $r)
      Write-Output ("readback => " + (Q $Name 450))
      if ($r -match 'ERR') { exit 1 }
    }

    'apply' {
      Write-Output ("CONFIG => " + (Q "CONFIG"))
      Start-Sleep -Milliseconds 800
      Write-Output ("FLT    => " + (Q "FLT"))
      Write-Output ("SAVE   => " + (Q "SAVE"))
    }

    'save' {
      Write-Output ("SAVE => " + (Q "SAVE"))
    }

    'setup' {
      Write-Output ("FLT before => " + (Q "FLT"))
      Write-Output ("MPHASE before => " + (Q "MPHASE"))
      Write-Output ("MOTORSETUP => " + (Q "MOTORSETUP"))
      $sw = [System.Diagnostics.Stopwatch]::StartNew()
      $enabled = $false
      $last = ""
      $done = $false
      while ($sw.Elapsed.TotalSeconds -lt $TimeoutSec) {
        Start-Sleep -Milliseconds 1300
        $st = Q "MOTORSETUPST" 800
        if ($st -ne $last) {
          Write-Output ("[{0,5:N1}s] {1}" -f $sw.Elapsed.TotalSeconds, $st)
          $last = $st
        }
        if (-not $enabled -and $st -match 'Wait for enable') {
          Write-Output ("   EN => " + (Q "EN"))
          Start-Sleep -Milliseconds 400
          Write-Output ("   ACTIVE=" + (Q "ACTIVE" 400) + " READY=" + (Q "READY" 400))
          $enabled = $true
        }
        if ($st -match 'Wait for configuration') {
          Write-Output ("   CONFIG => " + (Q "CONFIG"))
          Start-Sleep -Milliseconds 600
        }
        if ($st -match 'Succeeded') { $done = $true; break }
        if ($st -match 'Failed') { Write-Output ("FAILED, FLT: " + (Q "FLT")); break }
      }
      if (-not $done) { Write-Output "timeout or failure" }
      Write-Output ("K => " + (Q "K"))
      Start-Sleep -Milliseconds 400
      Write-Output ("MPHASE after => " + (Q "MPHASE"))
      Write-Output ("MFBDIR => " + (Q "MFBDIR" 400) + "  MENCRES => " + (Q "MENCRES" 400) + "  MENCZPOS => " + (Q "MENCZPOS" 400))
      Write-Output ("FLT => " + (Q "FLT" 400))
      if ($done) { Write-Output ("SAVE => " + (Q "SAVE")) }
    }

    'zero' {
      if ((Q "OPMODE" 400) -notmatch 'OPMODE 8') {
        Write-Output ("OPMODE 8 => " + (Q "OPMODE 8"))
        Start-Sleep -Milliseconds 400
      }
      Write-Output ("EN => " + (Q "EN"))
      Start-Sleep -Milliseconds 500
      Write-Output ("ACTIVE=" + (Q "ACTIVE" 400) + " FLT=" + (Q "FLT" 400))
      Write-Output ("PFB before => " + (Q "PFB" 400))
      Write-Output ("HOMECMD => " + (Q "HOMECMD"))
      $sw = [System.Diagnostics.Stopwatch]::StartNew()
      while ($sw.Elapsed.TotalSeconds -lt 30) {
        Start-Sleep -Milliseconds 700
        $h = Q "HOMECMDST" 400
        if ($h -match 'Succeeded|Failed|Not Issued') { Write-Output ("   " + $h); break }
      }
      Write-Output ("PFB after => " + (Q "PFB" 400) + "  HOMESTATE=" + (Q "HOMESTATE" 400))
      Write-Output ("K => " + (Q "K"))
      Write-Output ("SAVE => " + (Q "SAVE"))
    }

    'move' {
      if ((Q "OPMODE" 400) -notmatch 'OPMODE 8') { Write-Output ("OPMODE 8 => " + (Q "OPMODE 8")); Start-Sleep -Milliseconds 400 }
      Write-Output ("ACC $Acc => " + (Q "ACC $Acc"))
      Write-Output ("DEC $Dec => " + (Q "DEC $Dec"))
      Write-Output ("EN => " + (Q "EN"))
      Start-Sleep -Milliseconds 500
      Write-Output ("ACTIVE=" + (Q "ACTIVE" 400) + " FLT=" + (Q "FLT" 400))
      Write-Output ("PFB start => " + (Q "PFB" 400))
      Write-Output ("MOVEABS $Dist $Vel => " + (Q "MOVEABS $Dist $Vel"))
      $limit = [math]::Abs($Dist) * 1.15 + 5
      $sw = [System.Diagnostics.Stopwatch]::StartNew()
      $stopped = $false
      while ($sw.Elapsed.TotalSeconds -lt 60) {
        Start-Sleep -Milliseconds 500
        $pf = Q "PFB" 300
        $pe = Q "PE" 300
        $ip = Q "INPOS" 300
        $vv = Q "V" 300
        $val = Get-Num $pf
        Write-Output ("[{0,4:N1}s] {1} | {2} | {3} | {4}" -f $sw.Elapsed.TotalSeconds, $pf, $pe, $ip, $vv)
        if ($val -gt $limit -or $val -lt (0 - $limit)) {
          Write-Output "!! overtravel guard, STOP"
          [void](Q "STOP" 400); break
        }
        if ((Q "FLT" 300) -match 'FLT \d') { Write-Output "!! fault, STOP"; [void](Q "STOP" 400); break }
        if (($ip -match 'INPOS 1') -and ($vv -match 'V -?0\.000') -and $sw.Elapsed.TotalSeconds -gt 2) { $stopped = $true; break }
      }
      Write-Output ("result: PFB=" + (Q "PFB" 400) + " PE=" + (Q "PE" 400) + " INPOS=" + (Q "INPOS" 400) + " FLT=" + (Q "FLT" 400))
      Write-Output ("K => " + (Q "K"))
      if ($stopped) { Write-Output "IN POSITION" }
    }
  }
}
finally {
  if ($sp -ne $null -and $sp.IsOpen) {
    try { $sp.DiscardInBuffer(); $b = [System.Text.Encoding]::ASCII.GetBytes("K`r`n"); $sp.Write($b, 0, $b.Length); Start-Sleep -Milliseconds 300 } catch {}
    $sp.Close()
  }
}
