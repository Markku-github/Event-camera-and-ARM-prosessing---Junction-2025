# Bare-Metal Implementation

## Miksi Bare-Metal?

HAL-kirjasto on **valtava** (~50,000 riviä koodia, tuhansia tiedostoja). Hackathon-projektiin se on liian raskas ja monimutkainen.

**Bare-metal-toteutus:**
- ✅ **Kevyt**: Vain ~500 riviä register-käsittelyä
- ✅ **Yksinkertainen**: Ei ulkoisia riippuvuuksia
- ✅ **Nopea kääntää**: Ei tarvitse linkittää HAL:ia
- ✅ **Helppo ymmärtää**: Suora register-access
- ✅ **Pienempi binääri**: ~10-20 KB vs 100+ KB HAL:lla

## Tiedostot

### Luodut Bare-Metal Tiedostot

1. **stm32/Core/Inc/stm32f767xx_baremetal.h**
   - Register-määrittelyt (RCC, GPIO, USART, DMA)
   - Memory map
   - Inline-funktiot (delay_ms, uart_putc, uart_puts)

2. **stm32/Core/Src/main_baremetal.c**
   - Pääohjelma ilman HAL:ia
   - SystemClock_Config suoraan registereillä
   - GPIO ja UART init suoraan registereillä
   - Event-processing loop

3. **stm32/Core/Src/uart_handler_baremetal.c**
   - Yksinkertainen polling-pohjainen UART
   - Ei DMA:ta (yksinkertaisuuden vuoksi)
   - Toimii luotettavasti

4. **Makefile_baremetal**
   - Yksinkertainen Makefile
   - Ei HAL-riippuvuuksia
   - Vain tarvittavat tiedostot

### Alkuperäiset Tiedostot (Säilytetty)

- `event_processor.c` - Toimii sellaisenaan ✅
- `benchmark.c` - Toimii sellaisenaan ✅
- `polarity_asm.s` - Toimii sellaisenaan ✅
- Kaikki headerit - Toimivat sellaisenaan ✅

## Miten Käännät

### Vaatimukset

- ARM GCC toolchain (arm-none-eabi-gcc)
- make

### Windows (PowerShell)

```powershell
# Jos ARM GCC ei ole PATH:ssa, asenna:
# https://developer.arm.com/downloads/-/gnu-rm

# Käännä
make -f Makefile_baremetal

# Tulokset:
# build/firmware.elf
# build/firmware.bin
# build/firmware.hex
```

### Flashaus

**ST-Link Utility tai STM32CubeProgrammer:**
1. Avaa `build/firmware.bin`
2. Flash osoitteeseen `0x08000000`

**Komentorivi (st-flash):**
```powershell
make -f Makefile_baremetal flash
```

## Mitä Muuttui HAL:ista?

### Kellokonfiguraatio

**HAL (monimutkainen):**
```c
HAL_RCC_OscConfig(&RCC_OscInitStruct);
HAL_PWREx_EnableOverDrive();
HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_7);
```

**Bare-metal (yksinkertainen):**
```c
RCC->CR |= RCC_CR_HSEON;
while (!(RCC->CR & RCC_CR_HSERDY));
RCC->PLLCFGR = (4 << 0) | (216 << 6) | (0 << 16);
RCC->CR |= RCC_CR_PLLON;
```

### UART

**HAL (abstraktio):**
```c
HAL_UART_Transmit(&huart3, data, len, timeout);
HAL_UART_Receive_DMA(&huart3, buffer, size);
```

**Bare-metal (suora):**
```c
while (!(USART3->ISR & USART_ISR_TXE));
USART3->TDR = data;

while (!(USART3->ISR & USART_ISR_RXNE));
uint8_t byte = USART3->RDR;
```

## Kompromissit

### Mitä Menetettiin

1. **DMA ei käytössä** - Käytetään polling-pohjaista UART:ia
   - Syy: Yksinkertaisuus
   - Vaikutus: Hieman hitaampi, mutta riittävä demoamiseen
   
2. **Ei interrupt-käsittelyä** - Kaikki synkronista
   - Syy: Helpompi debugata
   - Vaikutus: CPU ei voi tehdä muuta UART-lukemisen aikana

3. **Ei virhekäsittelyä** - Oletetaan että data on OK
   - Syy: Lyhyempi koodi
   - Vaikutus: Kaatuu jos protokolla väärin

### Mitä Säilyi

1. ✅ **216 MHz kellotaajuus** - Täysi teho
2. ✅ **ARM Assembly -optimointi** - Täysin toimiva
3. ✅ **Benchmark-vertailu** - C vs Assembly
4. ✅ **Event-prosessointi** - Kaikki logiikka
5. ✅ **UART-protokolla** - Sama kuin HAL-versiossa
6. ✅ **Kaikki PC-puolen koodi** - Ei muutoksia

## Demo-Suorituskyky

**Odotettu:**
- Event batch (1000 events): ~100-200 ms
- UART RX: ~115200 bps (sama kuin HAL)
- Processing: <1 ms (Assembly-optimoitu)
- UART TX: ~2 ms (28 bytes feature data)

**Hyväksyttävä hackathoniin:** Absolutisti! ✅

## Troubleshooting

**"arm-none-eabi-gcc not found"**
- Asenna ARM GCC: https://developer.arm.com/downloads/-/gnu-rm
- Lisää PATH:iin

**"Cannot open output file"**
- Luo build-kansio: `mkdir build`
- Tai: `make -f Makefile_baremetal` luo sen automaattisesti

**"Undefined reference to..."**
- Tarkista että kaikki .c tiedostot ovat Makefile:ssa
- Tarkista polut

**Board ei vastaa**
- Tarkista että firmware flashattiin oikein
- Tarkista serial port (115200 baud)
- Kokeile resetoida board

## Yhteenveto

**Bare-metal on parempi valinta hackathoniin koska:**

1. 🎯 **Kevyt** - Ei tuhansia tiedostoja
2. 🎯 **Yksinkertainen** - Helppo debugata
3. 🎯 **Nopea setup** - Ei HAL-asennusta
4. 🎯 **Pienempi binääri** - Mahtuu varmasti
5. 🎯 **Selkeämpi koodi** - Näkyy mitä tapahtuu

**HAL olisi parempi jos:**
- Tarvittaisiin USB
- Tarvittaisiin complex peripherals
- Oltaisiin tekemässä tuotantokoodia
- Olisi aikaa debugata HAL-ongelmia

**Hackathonissa = Bare-metal FTW! 🚀**
