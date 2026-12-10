# Transmission Media

Brief: Transmission media are the physical paths that carry signals between devices. They are either guided (twisted pair, coaxial cable, optical fiber) or unguided (radio/Wi-Fi, microwave, infrared, satellite). The choice trades off bandwidth, distance, noise immunity, latency, cost and mobility, and Nyquist and Shannon set the theoretical ceiling on how many bits a channel can carry.

## Detailed Theory

### Key Characteristics
- **Bandwidth**: the range of frequencies a medium passes (Hz). It caps the achievable bit rate (see Nyquist/Shannon).
- **Attenuation**: signal loss with distance, in decibels: dB = 10 log10(P_out / P_in). Halving the power is -3 dB; -10 dB leaves 10%.
- **Propagation speed**: about 2 x 10^8 m/s in fiber and copper (~2/3 of c), close to c in air. Rule of thumb: **~5 us per km of fiber**, so 1000 km is about 5 ms one way.
- **Noise immunity**: susceptibility to EMI/RFI and crosstalk.
- **Cost, installation and power**, including whether the medium can deliver power (PoE over twisted pair).

## Guided Media

### Twisted Pair
Four pairs of insulated copper wires, each pair twisted, terminated with RJ45 (8P8C) connectors.
- **Why twist?** Each pair carries a differential signal. External noise couples almost equally into both wires and cancels at the receiver. Different twist rates per pair reduce **crosstalk** between pairs.
- **UTP** (unshielded): cheap, thin, flexible; the default for office LANs.
- **STP / FTP** (shielded: foil and/or braid around pairs or the whole cable; ISO names such as F/UTP, S/FTP): better against EMI and alien crosstalk (between neighboring cables). Costlier, stiffer, and the shield must be grounded properly or it can act as an antenna.
- **Distance limit**: Ethernet over twisted pair is specified for a **100 m channel** (90 m fixed cabling + 10 m patch cords). Beyond that, attenuation, crosstalk and timing margins break.

| Category | Bandwidth | Typical Ethernet support | Max distance |
|----------|-----------|--------------------------|--------------|
| Cat5 | 100 MHz | 100 Mbps (100BASE-TX); legacy | 100 m |
| Cat5e | 100 MHz | 1 Gbps (1000BASE-T) | 100 m |
| Cat6 | 250 MHz | 1 Gbps; 10 Gbps only on shorter runs (up to ~55 m) | 100 m (1G) |
| Cat6a | 500 MHz | 10 Gbps (10GBASE-T) | 100 m |
| Cat8 | 2000 MHz | 25/40 Gbps (25G/40GBASE-T), data center only | 30 m |

Cat7 (600 MHz) is an ISO class not recognized by TIA and is rarely used. **PoE** powers APs, phones and cameras over the same cable: roughly 15 W (802.3af), 30 W (802.3at), 60-90 W (802.3bt) at the switch port.

### Coaxial Cable
Center conductor, insulating dielectric, braided/foil shield, outer jacket. The shield gives good noise immunity and higher bandwidth than early twisted pair.
- Legacy Ethernet: 10BASE5 "thick" (500 m segments) and 10BASE2 "thin" (185 m), both shared-bus CSMA/CD.
- Today: cable TV and cable broadband (DOCSIS over hybrid fiber-coax), RF antenna feeds.
- **Twinax DAC** (direct-attach copper) cables in data centers are a coax relative: very low cost and latency, but only a few meters (passive DACs typically up to ~5 m).

### Optical Fiber
A glass **core** surrounded by **cladding** with a lower refractive index. Light stays in the core by **total internal reflection**. Each direction needs its own fiber (or wavelength).

| | Single-mode (SMF) | Multi-mode (MMF) |
|--|-------------------|------------------|
| Core diameter | ~8-10 um (9/125) | 50 or 62.5 um (50/125, 62.5/125) |
| Light source | Lasers, 1310 / 1550 nm | VCSELs/LEDs, mainly 850 nm |
| Dispersion | One mode, no modal dispersion | Many modes arrive at different times (modal dispersion) |
| Reach | ~10 km (10GBASE-LR), ~40 km (ER), thousands of km with amplifiers + DWDM | Hundreds of meters: 10GBASE-SR 300 m on OM3 / 400 m on OM4; 100GBASE-SR4 70 m / 100 m |
| Attenuation | ~0.2 dB/km at 1550 nm, ~0.35 dB/km at 1310 nm | Higher (a few dB/km at 850 nm) |
| Cost | Cable cheap; optics historically pricier | Optics cheaper; cable grade (OM3/OM4/OM5) matters |
| Jacket color (convention) | Yellow (OS1/OS2) | Orange (OM1/OM2), aqua (OM3/OM4), lime (OM5) |
| Use | Campus/metro/long-haul, DC interconnect | Inside buildings and data center rows |

Fiber advantages: enormous bandwidth-distance product, immunity to EMI, electrical isolation (no ground loops, safe between buildings), hard to tap without detection, thin and light. Disadvantages: transceiver cost, fragility (minimum bend radius, dirty connectors), splicing skill, and no PoE. Common connectors: LC, SC, and MPO/MTP for parallel optics (e.g., SR4).

## Unguided (Wireless) Media
Signals radiate through free space. Wireless is a **shared medium**, so devices need a MAC protocol such as CSMA/CA (see [MAC Protocols](./mac-protocols.md)). Higher frequencies offer more spectrum (bandwidth) but suffer more path loss and are absorbed more by walls and rain.

### Radio (Wi-Fi, Cellular)
- Omnidirectional, passes through walls, supports mobility.
- **Wi-Fi bands**: 2.4 GHz has longer range and better wall penetration, but is crowded, with only 3 non-overlapping 20 MHz channels in the common plan (1, 6, 11). 5 GHz has many more channels and higher rates but shorter range. 6 GHz (Wi-Fi 6E/7) has wide, clean channels and the shortest range.
- Generations: Wi-Fi 4 = 802.11n, Wi-Fi 5 = 802.11ac, Wi-Fi 6/6E = 802.11ax, Wi-Fi 7 = 802.11be. Advertised PHY rates are shared by all clients, and real throughput is much lower.

### Terrestrial Microwave
- High-frequency (GHz) **point-to-point** links between directional dish antennas on towers; requires **line of sight**.
- Earth's curvature and obstacles limit hops to roughly tens of km. Higher bands suffer **rain fade**.
- Uses: cellular backhaul, rural/remote links, crossing rivers or rough terrain, temporary links.
- **Low latency**: radio in air travels near c versus ~2/3 c in fiber, and towers can follow a straighter path than fiber routes. High-frequency trading firms run microwave links between exchanges for this reason.

### Infrared
- Short range, line of sight, does not pass through walls. That gives natural room-level isolation but no mobility across rooms.
- Uses: TV remotes, some sensors; IrDA data links are legacy.

### Satellite
| Orbit | Altitude | Latency | Notes |
|-------|----------|---------|-------|
| GEO (geostationary) | 35,786 km | Ground-satellite-ground one way ~240 ms, so RTT >= ~480 ms (often ~600 ms+ in practice) | Appears fixed, so dishes do not track; 3 satellites cover most of Earth except the poles |
| MEO | Between LEO and GEO (GPS at ~20,200 km) | In between; depends on altitude | Navigation (GPS), some broadband |
| LEO | Below ~2,000 km (Starlink ~550 km) | Physics adds only a few ms; real RTTs are typically a few tens of ms | Needs large constellations, frequent handoffs, often inter-satellite laser links |

Satellite advantages: coverage anywhere (ships, planes, remote areas) and broadcast. Disadvantages: GEO latency hurts interactive apps and TCP, weather fade, and cost.

## Transmission Impairments
| Impairment | What happens | Mitigation |
|------------|--------------|------------|
| **Attenuation** | Signal weakens with distance; worse at higher frequencies in copper | Amplifiers (analog; boost noise too), repeaters/regenerators (digital; restore a clean signal), better media, shorter runs |
| **Distortion / dispersion** | Frequency components (copper) or modes/wavelengths (fiber) arrive at different times, smearing symbols into each other (intersymbol interference) | Equalization, SMF instead of MMF, dispersion compensation, lower symbol rate |
| **Noise** | Thermal noise (always present), impulse noise (spikes), induced noise | Shielding, differential signaling, error detection/correction |
| **EMI / crosstalk** | Coupling from motors, power lines or radios (EMI), or from adjacent pairs and cables (NEXT/FEXT, alien crosstalk) | Twisting, shielding (STP), cable separation, fiber |

**Signal-to-noise ratio**: SNR_dB = 10 log10(S/N). For example, S/N = 1000 is 30 dB.

## Channel Capacity: Nyquist and Shannon

### Nyquist (Noiseless Channel)
**Max bit rate = 2 x B x log2(L)**, where B = bandwidth (Hz) and L = number of signal levels.
- More levels mean more bits per symbol, but levels get closer together and noise makes them indistinguishable, so L cannot grow forever.
- Related: bit rate = baud (symbols/s) x bits per symbol. 16-QAM carries 4 bits per symbol.

### Shannon (Noisy Channel)
**C = B x log2(1 + S/N)**, with S/N as a linear ratio (not dB).
- The absolute upper bound for any encoding, no matter how many levels.
- Capacity grows **linearly with bandwidth** but only **logarithmically with SNR**: at high SNR, doubling the signal power adds only about 1 bit/s per Hz.

### Worked Examples
```
1) Telephone line: B = 3000 Hz, SNR = 30 dB  ->  S/N = 10^(30/10) = 1000
   Shannon: C = 3000 x log2(1001) = 3000 x 9.97 ~ 29.9 kbps

2) Nyquist on the same line, noiseless:
   L = 2: 2 x 3000 x 1 = 6 kbps     L = 4: 2 x 3000 x 2 = 12 kbps

3) Design: B = 1 MHz, S/N = 63 (~18 dB)
   Shannon ceiling: C = 10^6 x log2(64) = 6 Mbps
   Choose 4 Mbps for margin, then Nyquist gives the levels needed:
   4 x 10^6 = 2 x 10^6 x log2(L)  ->  log2(L) = 2  ->  L = 4 levels
```
Use Shannon for the ceiling, then Nyquist to choose the number of levels for a practical rate.

## Selection Trade-offs
| Medium | Typical speed | Typical reach | EMI immunity | Cost | Typical use |
|--------|---------------|---------------|--------------|------|-------------|
| UTP (Cat6a) | 1-10 Gbps | 100 m | Moderate | Low | Desks, APs (PoE), server access |
| STP | 1-10 Gbps | 100 m | Good | Medium | Factories, high-EMI areas |
| Twinax DAC | 10-400 Gbps | A few m | Good | Very low | In-rack server-to-ToR |
| Coax | Up to multi-Gbps shared (DOCSIS) | Km with amplifiers | Good | Low | Cable broadband/TV |
| Multi-mode fiber | 10-400 Gbps | ~70-400 m | Immune | Medium | In-building backbone, DC rows |
| Single-mode fiber | 10 Gbps-Tbps (DWDM) | 10-80 km per span; global with amplifiers | Immune | Medium-high (optics) | Campus, metro, long-haul, DCI |
| Wi-Fi | Hundreds of Mbps to Gbps, shared | Tens of m indoors | Poor | Low | Mobile/client access |
| Microwave | Hundreds of Mbps to Gbps | Tens of km per hop | Weather-sensitive | Medium | Backhaul, low-latency links |
| GEO satellite | Tens to hundreds of Mbps | Global | Weather-sensitive | High | Remote areas, broadcast |
| LEO satellite | Up to hundreds of Mbps | Global | Weather-sensitive | Medium-high | Remote broadband with lower latency |

## Practical Examples

### Data Center Spine-Leaf Cabling
```
Spine layer           [Spine-1]          [Spine-2]
                         |   \            /   |
                         |     \        /     |     Leaf-spine uplinks: fiber, 100G/400G
                         |       \    /       |     (MMF SR optics within a hall,
                         |       /    \       |      SMF for longer runs)
                         |     /        \     |
Leaf layer (ToR)      [Leaf-1]           [Leaf-2]
                       |  |  |            |  |  |    Server links: copper DAC
Servers                S  S  S            S  S  S    (10/25G, a few m) or Cat6a 10GBASE-T
```
- Every leaf connects to every spine, so any server-to-server path is leaf-spine-leaf (equal-cost, predictable latency).
- **Uplinks use fiber**: runs between rows exceed copper reach, and twisted pair tops out at 40GBASE-T over 30 m. 100/400G needs optics.
- **Short in-rack runs use copper DAC**: cheapest, lowest power and latency. 10GBASE-T over Cat6a reuses structured cabling but its PHYs draw more power and add more latency than DAC or optics.
- Between data centers: SMF with long-reach or DWDM optics.

### Inspecting the Physical Link
```bash
ethtool eth0                    # Linux: Speed, Duplex, Port (Twisted Pair / FIBRE / Direct Attach Copper)
sudo ethtool -m eth0            # Linux: SFP/QSFP module info (type, wavelength, optical power if supported)
iw dev wlan0 link               # Linux Wi-Fi: signal strength (dBm) and current bitrate
ifconfig en0 | grep media       # macOS: negotiated media, e.g. 1000baseT <full-duplex>
```

## Interview Questions

1. **Q: What are the trade-offs between copper and fiber?**
   **A:** Copper is cheap, easy to terminate, carries PoE and works well up to 100 m, but it is distance-limited and susceptible to EMI and crosstalk. Fiber offers far higher bandwidth over kilometers, EMI immunity, electrical isolation and better security. Its costs are pricier optics, fragility and the absence of power delivery.

2. **Q: When would you choose microwave over fiber?**
   **A:** When trenching is too slow, expensive or impossible (rivers, mountains, rural areas, temporary sites), or when latency matters: signals in air travel near c versus ~2/3 c in fiber, over straighter paths. Microwave needs line of sight, towers every tens of km, suffers rain fade and has far less capacity than fiber.

3. **Q: What is the difference between single-mode and multi-mode fiber?**
   **A:** SMF has a ~9 um core carrying one light mode from a laser (1310/1550 nm), so there is no modal dispersion and it reaches tens of km and more. MMF has a 50/62.5 um core carrying many modes from cheaper 850 nm VCSELs. Modal dispersion limits it to hundreds of meters, which suits buildings and data centers.

4. **Q: Why are the wires in twisted pair twisted, and when would you use STP?**
   **A:** Twisting makes external noise couple equally into both wires of a differential pair, so it cancels at the receiver. Varying twist rates also reduce crosstalk between pairs. STP adds shielding for high-EMI environments or dense 10G runs, at higher cost and with a grounding requirement.

5. **Q: Why is twisted-pair Ethernet limited to 100 m?**
   **A:** The standards budget attenuation, crosstalk and delay for a 100 m channel (90 m permanent link + 10 m patch cords). Beyond that the SNR margin disappears and errors rise.

6. **Q: What is the difference between Nyquist and Shannon capacity?**
   **A:** Nyquist (2B log2 L) gives the maximum rate of a noiseless channel for L signal levels. Shannon (B log2(1 + S/N)) is the hard upper bound for a noisy channel regardless of encoding. For example, a 3 kHz line at 30 dB SNR is capped at about 30 kbps.

7. **Q: How can you increase a channel's capacity?**
   **A:** Increase the bandwidth (capacity grows linearly) or improve the SNR (it grows only logarithmically). In practice: wider channels, better cable or fiber, shielding, shorter runs, and higher-order modulation once the SNR allows it.

8. **Q: Why does GEO satellite internet have high latency, and how does LEO fix it?**
   **A:** GEO satellites orbit at ~35,786 km, so a signal travels ~72,000 km up and down: ~240 ms one way and ~480 ms+ round trip from physics alone. LEO constellations orbit at a few hundred to ~2,000 km, cutting propagation delay to a few ms. The costs are many satellites and constant handoffs.

9. **Q: 2.4 GHz vs 5 GHz Wi-Fi?**
   **A:** 2.4 GHz has better range and wall penetration but is congested, with only 3 non-overlapping channels and interference from Bluetooth and microwaves. 5 GHz (and 6 GHz) offer many more and wider channels, so throughput is higher and interference lower, but range is shorter.

10. **Q: Distinguish attenuation, distortion and noise.**
    **A:** Attenuation is loss of signal strength with distance. Distortion (dispersion) is the change of signal shape because components travel at different speeds, which causes intersymbol interference. Noise is unwanted energy added to the signal (thermal, impulse, EMI, crosstalk).

11. **Q: What is the difference between an amplifier and a repeater?**
    **A:** An amplifier boosts the analog signal along with any noise, so noise accumulates over many stages. A repeater (regenerator) decodes the digital bits and retransmits a clean signal, which resets the noise.

12. **Q: In a spine-leaf data center, why use fiber for uplinks and copper for server links?**
    **A:** Leaf-spine runs span rows and need 100/400G, beyond twisted pair's reach and speed, so optics are required. In-rack server links of a few meters are cheapest, lowest-power and lowest-latency with copper DACs (or Cat6a where 10GBASE-T fits).

## Related Topics
- [OSI Model](./osi-model.md) - the physical layer these media implement
- [MAC Protocols](./mac-protocols.md) - sharing a wireless or bus medium
- [Latency, Bandwidth, Throughput](./latency-bandwidth-throughput.md) - propagation delay and capacity in practice
- [Network Topologies](./network-topologies.md) - how media are arranged (star, bus, spine-leaf)
- [LAN vs WAN](./lan-vs-wan.md) - which media fit local vs wide-area links
