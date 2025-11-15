# Process All Event Camera Datasets - README

## Käyttö

### Peruskäyttö (300 batchia = ~10 sekunnin videot)
```powershell
.\scripts\process_all_datasets.ps1
```

### Pidemmät videot (600 batchia = ~20 sekuntia)
```powershell
.\scripts\process_all_datasets.ps1 -MaxBatches 600
```

### Lyhyemmät testivideot (150 batchia = ~5 sekuntia)
```powershell
.\scripts\process_all_datasets.ps1 -MaxBatches 150
```

### Muu COM-portti
```powershell
.\scripts\process_all_datasets.ps1 -Port COM5 -MaxBatches 300
```

## Tuotetut videot

Scripti käsittelee automaattisesti kaikki löytyvät datasetit ja tallentaa videot `video_output/` kansioon:

1. **01_fan_const_rpm.mp4** - Tuuletin vakionopeudella
2. **02_fan_varying_rpm.mp4** - Tuulettimen nopeus vaihtelee
3. **03_fan_varying_rpm_turning.mp4** - Tuuletin vaihtelee ja kääntyy
4. **04_drone_idle.mp4** - Drone leijuu paikallaan
5. **05_drone_moving.mp4** - Drone liikkuu tilassa
6. **06_fred_0.mp4** - FRED dataset (jos löytyy)

## Parametrit

- **`-Port`**: STM32 COM-portti (oletus: COM9)
- **`-MaxBatches`**: Videon pituus batcheina (oletus: 300)
  - 150 batchia ≈ 5 sekuntia @ 30fps
  - 300 batchia ≈ 10 sekuntia @ 30fps
  - 600 batchia ≈ 20 sekuntia @ 30fps

## Huomiot

- Scripti ohittaa automaattisesti puuttuvat tiedostot
- Jokaisen videon luominen vie aikaa riippuen batchien määrästä
- STM32:n täytyy olla kytkettynä ja flashattu oikealla firmwarella
- Videot tallennetaan MP4-muodossa 1280x720 resoluutiolla

## Esimerkkejä

### Nopea demo (kaikki 5 sekunnin videot)
```powershell
.\scripts\process_all_datasets.ps1 -MaxBatches 150
```

### Täysi demo (kaikki 10 sekunnin videot)
```powershell
.\scripts\process_all_datasets.ps1 -MaxBatches 300
```

### Pitkä analyysi (kaikki 20 sekunnin videot)
```powershell
.\scripts\process_all_datasets.ps1 -MaxBatches 600
```
