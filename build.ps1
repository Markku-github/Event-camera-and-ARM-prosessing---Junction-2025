# Build script for bare-metal firmware
# PowerShell script to compile without make

Write-Host "Building STM32 Bare-Metal Firmware..." -ForegroundColor Green

# Configuration
$CC = "arm-none-eabi-gcc"
$OBJCOPY = "arm-none-eabi-objcopy"
$SIZE = "arm-none-eabi-size"

$CFLAGS = "-mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard -DSTM32F767xx -Istm32/Core/Inc -Og -Wall -fdata-sections -ffunction-sections -g"
$LDFLAGS = "-mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard -specs=nano.specs -Tstm32/STM32F767ZITx_FLASH.ld -Wl,-Map=build/firmware.map -Wl,--gc-sections -lc -lm -lnosys"

# Create build directory
New-Item -ItemType Directory -Force -Path build | Out-Null

# Source files
$sources = @(
    "stm32/Core/Src/main_baremetal.c",
    "stm32/Core/Src/event_processor.c",
    "stm32/Core/Src/uart_handler_baremetal.c",
    "stm32/Core/Src/benchmark.c",
    "stm32/Core/Src/syscall.c",
    "stm32/Core/Src/sysmem.c"
)

$asm_sources = @(
    "stm32/Core/Src/polarity_asm.s",
    "stm32/Core/Src/startup_stm32f767xx.S"
)

$objects = @()

# Compile C sources
Write-Host "`nCompiling C sources..." -ForegroundColor Cyan
foreach ($src in $sources) {
    $basename = [System.IO.Path]::GetFileNameWithoutExtension($src)
    $obj = "build/$basename.o"
    $objects += $obj
    
    Write-Host "  $src"
    & $CC -c $CFLAGS.Split() $src -o $obj
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error compiling $src" -ForegroundColor Red
        exit 1
    }
}

# Compile assembly sources
Write-Host "`nCompiling assembly sources..." -ForegroundColor Cyan
foreach ($src in $asm_sources) {
    $basename = [System.IO.Path]::GetFileNameWithoutExtension($src)
    $obj = "build/$basename.o"
    $objects += $obj
    
    Write-Host "  $src"
    & $CC -c $CFLAGS.Split() $src -o $obj
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error compiling $src" -ForegroundColor Red
        exit 1
    }
}

# Link
Write-Host "`nLinking..." -ForegroundColor Cyan
& $CC $objects $LDFLAGS.Split() -o build/firmware.elf

if ($LASTEXITCODE -ne 0) {
    Write-Host "Error linking" -ForegroundColor Red
    exit 1
}

# Create bin and hex files
Write-Host "`nCreating binary files..." -ForegroundColor Cyan
& $OBJCOPY -O ihex build/firmware.elf build/firmware.hex
& $OBJCOPY -O binary -S build/firmware.elf build/firmware.bin

# Show size
Write-Host "`nFirmware size:" -ForegroundColor Cyan
& $SIZE build/firmware.elf

Write-Host "`nBuild complete!" -ForegroundColor Green
Write-Host "Output files:" -ForegroundColor Yellow
Write-Host "  build/firmware.elf"
Write-Host "  build/firmware.bin"
Write-Host "  build/firmware.hex"
