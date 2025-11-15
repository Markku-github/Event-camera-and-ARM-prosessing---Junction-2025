# Process All Event Camera Datasets
# Creates videos from all .dat files using STM32 processing

param(
    [string]$Port = "COM9",
    [int]$MaxBatches = 300  # Adjust this to change video length (300 = ~10 seconds @ 30fps)
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Event Camera Dataset Video Creator" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Configuration:" -ForegroundColor Yellow
Write-Host "  COM Port: $Port"
Write-Host "  Max Batches: $MaxBatches"
Write-Host "  Output: video_output/"
Write-Host ""

# Ensure output directory exists
$outputDir = "video_output"
if (-not (Test-Path $outputDir)) {
    New-Item -ItemType Directory -Path $outputDir | Out-Null
    Write-Host "Created output directory: $outputDir" -ForegroundColor Green
}

# Define all datasets to process
$datasets = @(
    @{
        Name = "Fan - Constant RPM"
        Input = "data/fan/fan_const_rpm.dat"
        Output = "video_output/01_fan_const_rpm.mp4"
        Description = "Tuuletin vakionopeudella (~1100 RPM, ~10s)"
    },
    @{
        Name = "Fan - Varying RPM"
        Input = "data/fan/fan_varying_rpm.dat"
        Output = "video_output/02_fan_varying_rpm.mp4"
        Description = "Tuulettimen nopeus vaihtelee (1100-1300 RPM, ~20s)"
    },
    @{
        Name = "Fan - Varying RPM + Turning"
        Input = "data/fan/fan_varying_rpm_turning.dat"
        Output = "video_output/03_fan_varying_rpm_turning.mp4"
        Description = "Tuuletin vaihtelee ja kääntyy (~25s)"
    },
    @{
        Name = "Drone - Idle"
        Input = "data/drone_idle/drone_idle.dat"
        Output = "video_output/04_drone_idle.mp4"
        Description = "Drone leijuu paikallaan (~10s)"
    },
    @{
        Name = "Drone - Moving"
        Input = "data/drone_moving/drone_moving.dat"
        Output = "video_output/05_drone_moving.mp4"
        Description = "Drone liikkuu tilassa (~20s)"
    }
)

# Check if .dat file exists (optional FRED dataset)
if (Test-Path "data/fred-0/fred-0.dat") {
    $datasets += @{
        Name = "FRED-0"
        Input = "data/fred-0/fred-0.dat"
        Output = "video_output/06_fred_0.mp4"
        Description = "FRED dataset sample"
    }
}

# Process counter
$total = $datasets.Count
$current = 0
$successful = 0
$failed = 0

Write-Host "Found $total datasets to process" -ForegroundColor Cyan
Write-Host ""

# Process each dataset
foreach ($dataset in $datasets) {
    $current++
    
    Write-Host "[$current/$total] Processing: $($dataset.Name)" -ForegroundColor Green
    Write-Host "  Description: $($dataset.Description)" -ForegroundColor Gray
    Write-Host "  Input:  $($dataset.Input)" -ForegroundColor Gray
    Write-Host "  Output: $($dataset.Output)" -ForegroundColor Gray
    
    # Check if input file exists
    if (-not (Test-Path $dataset.Input)) {
        Write-Host "  [SKIP] Input file not found" -ForegroundColor Yellow
        Write-Host ""
        $failed++
        continue
    }
    
    # Run video creator
    Write-Host "  [PROCESSING] Creating video..." -ForegroundColor Cyan
    $startTime = Get-Date
    
    try {
        python pc/video_creator.py $Port $dataset.Input $dataset.Output --max-batches $MaxBatches
        
        if ($LASTEXITCODE -eq 0) {
            $endTime = Get-Date
            $duration = ($endTime - $startTime).TotalSeconds
            Write-Host "  [SUCCESS] Video created in $([math]::Round($duration, 1))s" -ForegroundColor Green
            $successful++
        } else {
            Write-Host "  [FAILED] Video creation failed (exit code: $LASTEXITCODE)" -ForegroundColor Red
            $failed++
        }
    } catch {
        Write-Host "  [ERROR] $($_.Exception.Message)" -ForegroundColor Red
        $failed++
    }
    
    Write-Host ""
}

# Summary
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Processing Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Total:      $total datasets" -ForegroundColor White
Write-Host "Successful: $successful videos" -ForegroundColor Green
Write-Host "Failed:     $failed" -ForegroundColor $(if ($failed -gt 0) { "Red" } else { "Gray" })
Write-Host ""
Write-Host "Output directory: $outputDir" -ForegroundColor Yellow
Write-Host ""

# List created videos
if ($successful -gt 0) {
    Write-Host "Created videos:" -ForegroundColor Cyan
    Get-ChildItem $outputDir -Filter *.mp4 | Sort-Object Name | ForEach-Object {
        $size = [math]::Round($_.Length / 1MB, 2)
        Write-Host "  $($_.Name) ($size MB)" -ForegroundColor Gray
    }
}
