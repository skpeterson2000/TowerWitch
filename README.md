# TowerWitch

**GPS-enabled Amateur Radio Tower & Repeater Locator**

TowerWitch is a comprehensive amateur radio application that helps locate nearby radio repeaters and emergency services communication resources using GPS positioning. Perfect for mobile operation, emergency preparedness, and exploring new areas.

## Features

### 🗼 Multi-Service Support
- **ARMER** - Allied Radio Matrix for Emergency Response (Minnesota P25 trunked system)
- **SKYWARN** - Weather spotting repeater networks for severe weather operations
- **NOAA Weather Radio** - All 7 standard frequencies with distance calculations
- **Amateur Radio** - Repeaters across all bands (10m, 6m, 2m, 1.25m, 70cm, Simplex)
- **GPS Tracking** - Real-time location with bearing/distance calculations
- **Grid Systems** - Maidenhead, UTM, MGRS, USNG coordinate display

### 📱 Touch-Optimized Interface
- Large, readable fonts for mobile/tablet use
- **Night Mode** - Red-tinted display for night vision preservation
- **5-Tab Interface** - Streamlined tabbed layout with color-coded sections
- **Utilities Button** - Separate dialog for location tools and data management
- Touch-friendly controls and spacing
- **ELMER's look** - the same palette, type and labels as ELMER (`tw_theme.py` carries elmer.css's tokens), so the two read as one program on two screens; night mode is the same look in red

### 🌐 Live Data Integration
- **Radio Reference API** - Live repeater database access (premium account)
- **Your own CSV data** - exports you make under your own accounts, kept locally (not shipped)
- **Intelligent Caching** - Reduces API calls and enables offline operation
- **Static Fallbacks** - Works without internet connectivity
- **Auto-refresh** - Updates when you move to new locations

### 🎯 Key Capabilities
- **Real-time GPS** integration with gpsd
- **Distance & Bearing** calculations to all sites
- **Frequency Management** - Complete band plans and allocations
- **Emergency Services** - Quick access to public safety frequencies
- **Mobile Ready** - Optimized for Raspberry Pi and touch displays

### 📤 Export & Broadcasting
- **PDF Export** - Professional reports with configurable tower count (10 towers default)
- **UDP Broadcasting** - Real-time closest towers via JSON over UDP
- **Network Integration** - Broadcast location and tower data for external systems
- **Configurable Output** - Customizable broadcast intervals and destinations
- **Clean Logging** - Minimal console output with comprehensive error handling

## Versions

### TowerWitch-P (PyQt5) - v1.0 MVP ✅
- **Current stable release**
- Full-featured desktop application
- Mature PyQt5 interface
- Complete GPS and Radio Reference integration

### TowerWitch-K (Kivy) - v1.0 In Development 🚧
- Native touch interface
- Mobile deployment (Android APK)
- Cross-platform consistency
- Enhanced mobile features

## Installation

### Prerequisites
```bash
# Install system dependencies
sudo apt update
sudo apt install python3 python3-pip gpsd gpsd-clients

# Install Python dependencies
pip3 install PyQt5 requests utm maidenhead mgrs
```

### Quick Start
```bash
# Clone the repository
git clone https://github.com/skpeterson2000/TowerWitch.git
cd TowerWitch

# Use automated launcher (recommended)
chmod +x towerwitch.sh
./towerwitch.sh

# OR configure manually:
# Copy configuration template (optional - works without API)
cp towerwitch_config.ini.example towerwitch_config.ini
# Edit towerwitch_config.ini with your Radio Reference API credentials (optional)

# Run TowerWitch directly
python3 TowerWitch-P.py
```

The launcher also sees to the emoji on TowerWitch's labels and buttons. A
Pi can have the color emoji font and still draw empty boxes, because the
font is too far down the system's list for Qt to find. `towerwitch.sh`
runs `emoji_font.sh`, which copies one small font setting to
`~/.config/fontconfig/conf.d/75-emoji-fallback.conf`. It asks for no
password, applies to every program you start, and is undone by deleting
that file. Where the font itself is missing it says so, and how to get
it: `sudo apt install fonts-noto-color-emoji`.

**Note:** TowerWitch ships no repeater or public-safety data. See *Your data, not ours* below.

## Configuration

### Radio Reference API Setup (Recommended)
1. Sign up at [Radio Reference](https://www.radioreference.com/)
2. Get your API credentials from account settings
3. Edit `towerwitch_config.ini`:
```ini
[API]
radio_reference_username = your_username
radio_reference_password = your_password
```

### Your data, not ours

TowerWitch does not ship anybody's database. Repeater lists, trunked-system
site tables and agency channel lists come from Radio Reference and
RepeaterBook under *their* terms, which license the data to the person who
holds the account - so this repository carries none of it, and its history
was rewritten in September 2026 to remove exports that had been committed
earlier. What is here is the format and the code that reads it.

To fill it in, export for where you are under your own account and drop the
files in `data/` (the `.gitignore` keeps them out of commits):

- `data/*_radio_reference.csv` / `.pdf` - Radio Reference county or system exports
- `data/Repeater_Book_*.csv`, `data/fusion_*.csv`, `data/sky_warn.csv` - RepeaterBook exports
- `data/interoperability.csv` - a statewide interoperability export
- `data/trs_sites_*.csv`, `data/trs_tg_*.csv` - a trunked system's sites and talkgroups

What *is* shipped is public: `airport_frequencies.csv` (FAA-published
tower, ground, approach and CTAF frequencies - see `AIRPORT_README.md`) and
`amateur_simplex.csv` (the national simplex calling frequencies). With only
those on the shelf TowerWitch runs, shows GPS and grids, and says which
tabs are waiting for data.

### Programming a radio

TowerWitch does not program radios, and will not grow a worse copy of
something that already exists. If you have a connection, RepeaterBook does
this themselves and does it better:

- **CHIRP Export Builder** (free, on their website) builds a CHIRP-ready
  CSV for where you are, and CHIRP loads it into several hundred radios.
  RepeaterBook has supported CHIRP since 2011 and their exports are
  certified by CHIRP, RT Systems and G4HFQ.
- **RepeaterBook Connect** (their Android app, an annual in-app purchase)
  sends frequency, offset and tone straight into a supported radio over
  USB-OTG or Bluetooth - currently a named list of Icom, Kenwood and Yaesu
  models. It is an app feature, not a web one.

Use theirs. What TowerWitch is for is the other half of the problem: the
unit at the end of a coax run with no signal, no app store and no account
session. Export under your own account while you have a connection, carry
the CSV over, and **Import** on the ARMER tab takes it - RadioReference
sites, talkgroups and county exports, and RepeaterBook exports, each
recognised by its header rather than its filename. Nothing here needs a
network, a token, or anybody's approval to keep working, which is the
whole point of carrying it out to the field.

### GPS Configuration
TowerWitch uses `gpsd` for GPS data:
```bash
# Start GPS daemon
sudo systemctl enable gpsd
sudo systemctl start gpsd

# Test GPS connection
cgps -s
```

Run gpsd read-only. In `/etc/default/gpsd`:

```
GPSD_OPTIONS="-G -b"
```

Without `-b`, gpsd 3.22 (Raspberry Pi OS Bookworm) switches a u-blox 7 into
its binary protocol and then never asks it for the messages that carry
position and velocity. The last NMEA fix it saw is re-stamped every second, so
TowerWitch, cgps and everything else reading gpsd show a position that never
moves, while gpsmon (which decodes the receiver's packets itself) shows it
moving. `-b` leaves the receiver in NMEA mode, where it tracks. Restart gpsd
after changing it: `sudo systemctl restart gpsd.socket gpsd`.

The lists reload themselves once the vehicle is `refresh_miles` from where
they were loaded. In `towerwitch_config.ini`:

```ini
[GPS]
refresh_miles = 5
auto_refresh = true
```

`auto_refresh = false` flashes the Refresh button at that distance instead
and waits for a hand.

Everything TowerWitch prints goes to `logs/towerwitch.log` with a clock stamp
on each line (2 MB, three kept), so a run can be laid against `journalctl`
and gpsd's own record. `[GPS]` lines every 30 s give position, speed, heading,
fix, satellites and distance from the loaded data.

### This unit's location

Until a receiver has a fix, TowerWitch has to start somewhere, and on a
machine with no receiver it stays there. The place built into the program
is Minneapolis. Nothing about where your unit sits is in the program.

Set a location with **Set Manual Location** and it becomes this unit's
own: TowerWitch starts there from then on, in place of Minneapolis. It is
kept in `towerwitch_location.json` beside the program, readable by you
alone, and git ignores it. Only a location you set by hand is kept; a fix,
ELMER's word and a guess from the internet connection never are.

A unit travels. Once a location is set, a position more than 25 miles
from it means one of two things, and only you know which:

- **Field operations.** You are out with the unit and it will go home.
  A yellow flag under the top line says so and how far: "Field
  operations: 31 mi from Ames." The tables are for where you are; the
  unit's location is not touched.
- **Moved here.** The unit lives here now. Tap the flag and answer
  **Moved here**, and the present position becomes the unit's location.

Setting a manual location that far from the unit's own asks the same
question at once. One set again nearby is taken as the same place, said
more exactly. The Tkinter window starts at the unit's location too, but
only TowerWitch-P sets it and shows the flag.

### Giving a place

**Set Manual Location** has one line, and takes the place however you
have it. Type it and TowerWitch says what it read and shows the same
place in every format, before you press **Set location**:

| You have | Type it like |
| --- | --- |
| Decimal degrees | `42.0308, -93.6319` or `42.0308 N 93.6319 W` |
| Degrees and decimal minutes | `42 01.848 N, 93 37.914 W` |
| Degrees, minutes, seconds | `42°01'50.9"N 93°37'54.8"W` or `42 01 50.9 N 93 37 54.8 W` |
| A Maidenhead grid square | `EN32` or `EN32ea` (its center) |
| UTM | `15T 447693 4653389` |
| MGRS or USNG | `15TVG4769253389` or `15T VG 47692 53389` |

The marks for degrees, minutes and seconds may be left out, the letters
may be small, and with N S E W the longitude may come first. What cannot
be a place is not taken, and the line under the box says why.

**Pick on a map** opens a map to tap the place on instead: drag to move
it, the wheel or **+** and **−** to zoom, tap to mark, **Use this place**
to take it. The map's pictures are fetched from openstreetmap.org while
the map is open, so it needs the internet, and that site sees which area
you look at. Nothing is fetched until you open the map, nothing about the
unit goes with the request, and with no internet you can still type the
place. TowerWitch draws the map itself, so it works the same on a
Raspberry Pi 5, where a web view cannot start.

### OP25 Hand-off
The ARMER tab's **Send to OP25** button posts the selected site to a running
op25 `multi_rx` terminal. TowerWitch looks for one on this machine
(`localhost:8080`) and then at `[OP25] url` in `towerwitch_config.ini`:

```ini
[OP25]
url = http://192.168.1.31:8080/
```

The button is live only while an op25 is answering and ARMER sites are
loaded; otherwise it is greyed and says which of the two is missing. While
nothing answers, TowerWitch looks every ten seconds and the log says so once.

### UDP Broadcasting Configuration
TowerWitch can broadcast nearest tower data via UDP for integration with external systems:

```ini
[UDP]
enabled = true
port = 12345
broadcast_ip = 255.255.255.255
send_interval = 25
```

**Broadcasting Features:**
- **Real-time Data** - GPS location and closest ARMER towers
- **JSON Format** - Structured data for easy parsing
- **Configurable** - Port, IP, interval, and tower count
- **Smart Timing** - Automatic rate limiting to prevent spam

**What the packet says about position:** `gps_lat` and `gps_lon` are sent
only when the position is TowerWitch's own, from its receiver or set by
hand. `position_source` says where the position in use comes from
(`none`, `gps`, `manual`, `elmer`, `internet`), and `position_name` is
the name a hand-set place was given. The packet goes out every interval,
and at once when a place is set or let go. ELMER takes the fix; SITREP,
on the same unit, stands where it says for field operations.

**Test UDP Reception:**
```bash
# Use included test listener
python3 test_udp_listener.py

# Or with netcat
nc -ul 12345
```

**Broadcast Data Format:**
```json
{
  "timestamp": "2025-11-07T12:34:56",
  "source": "TowerWitch",
  "gps_lat": 44.9778,
  "gps_lon": -93.2650,
  "speed_mps": 15.5,
  "is_vehicle_speed": true,
  "closest_armer_towers": [
    {
      "site_name": "Tower Name",
      "distance": "2.3 mi",
      "bearing": "045°",
      "nac": "NAC123",
      "control_channels": "851.0125, 852.5125"
    }
  ]
}
```

## Usage

### Basic Operation
1. **Launch** TowerWitch-P.py
2. **GPS Lock** - Wait for GPS acquisition (shown in header)
   - Green "GPS: Active (Stationary)" - GPS locked, not moving
   - Green "GPS: Active (Walking X.X mph)" - GPS locked, walking speed
   - Orange "GPS: Active (Vehicle XX mph)" - GPS locked, vehicle speed
3. **Explore Tabs** - Browse available repeaters and services
4. **Night Mode** - Click 🌙 button for red-tinted night operations
5. **Fullscreen** - Press F11 for full-screen mobile operation

### Motion-Aware Updates
TowerWitch automatically adjusts update behavior based on your speed:
- **Stationary** (0-1.1 mph) - Full updates for all services
- **Walking** (1.1-5 mph) - Full updates for all services  
- **Vehicle** (>5 mph) - Smart updates: ARMER/SKYWARN every 25s, Amateur every 35s

### Tabs Overview
- **Location** - GPS coordinates, speed, heading + Grid systems (Maidenhead, UTM, MGRS)
- **ARMER** - Minnesota P25 emergency communication sites (10 closest towers default)
- **SKYWARN** - Weather spotting repeater networks for severe weather operations
- **NOAA** - Weather Radio frequencies (162.400-162.550 MHz) sorted by distance
- **Amateur** - Ham radio repeaters by band (10m, 6m, 2m, 1.25m, 70cm, Simplex)
- **Utilities** - Location tools and data management (accessed via 🔧 button)

### Data Sources & Modes
**With Radio Reference API:**
- Live repeater data from premium database
- Automatic location-based updates
- Comprehensive coverage

**Without API (CSV mode):**
- Your own exports in `data/` (see *Your data, not ours*)
- Simplex frequencies (`data/amateur_simplex.csv`)
- FAA airport frequencies (`data/airport_frequencies.csv`)
- Full offline operation

### Keyboard Shortcuts
- **F11** - Toggle fullscreen
- **Escape** - Exit fullscreen (when in fullscreen mode)
- **Ctrl+Q** - Quit application
- **Ctrl+C** - Quit application (alternative)
- **Ctrl+N** - Toggle night mode
- **Ctrl+R** - Refresh all data
- **Ctrl+P** - Export PDF to Downloads folder
- **Ctrl+E** - Export PDF to Downloads folder (alternative)
- **Ctrl+1** - Switch to Location tab
- **Ctrl+2** - Switch to ARMER tab
- **Ctrl+3** - Switch to SKYWARN tab
- **Ctrl+4** - Switch to NOAA tab
- **Ctrl+5** - Switch to Amateur tab

### Button Controls
- **🔄 Refresh All** - Force refresh all repeater data (Ctrl+R)
- **📄 Export PDF** - Export current data to PDF in Downloads folder (Ctrl+P or Ctrl+E)
- **🔧 Utilities** - Open utilities dialog with location tools and data management
- **🌙 Night Mode** - Toggle red-tinted night vision display (Ctrl+N)

### Advanced Features
- **Motion-Aware Updates** - Automatic update intervals based on GPS speed
- **Intelligent Caching** - Reduces API calls and enables offline operation
- **Distance & Bearing** - Calculated to all repeaters from current position
- **Color-Coded Display** - Tab colors and status indicators for quick identification
- **Touch Optimization** - Large buttons and readable fonts for mobile devices
- **Unified Location Tab** - GPS and coordinate systems in one view
- **PDF Export** - Professional reports with configurable tower count
- **Emergency Ready** - Works offline with CSV databases when API unavailable
- **NOAA Weather Radio** - All 7 standard frequencies with distance-based priority
- **Utilities Dialog** - Separate window for location tools and data management
- **UDP Broadcasting** - Real-time tower data for external systems integration
- **Clean UDP Logging** - Minimal console output with comprehensive error handling

### UDP Broadcasting Integration
TowerWitch can broadcast real-time location and tower data for integration with:

**Use Cases:**
- **External Mapping Systems** - Display tower locations on custom maps
- **Network Monitoring** - Track closest towers for RF planning
- **Logging Applications** - Record tower usage and location history
- **Emergency Coordination** - Share tower data with command centers
- **Mobile Applications** - Receive data from TowerWitch on other devices

**Setup:**
1. Enable UDP in configuration file or leave default (enabled)
2. Configure firewall if needed: `sudo ufw allow 12345/udp`
3. Test reception: `python3 test_udp_listener.py`
4. Integrate JSON data into your applications

**Data Updates:**
- Broadcasts every 25 seconds (configurable)
- Includes 2 closest ARMER towers (configurable)
- Automatic rate limiting to prevent network spam
- Only sends when tower data is available

## Serving repeaters to ELMER

Two Pis in one vehicle: only one has TowerWitch and the RadioReference
credentials. `repeater_service.py` lets the other one ask over the network
instead of copying a CSV by hand at a campsite.

```bash
python3 repeater_service.py          # serves on 0.0.0.0:8137
```

```
GET /api/repeaters?lat=46.59836&lon=-94.31539&radius_km=100

{"data": [
  {"call": "W0UJ", "output": 146.955, "input": 146.355, "offset": -0.6,
   "tone": "141.3", "location": "Nisswa", "lat": 46.5216, "lon": -94.2883}
]}
```

That is the shape TowerWitch already writes into `radio_cache`, so ELMER's
existing parser reads it unchanged. On the other machine:

```bash
./elmer.py --towerwitch-url http://192.168.1.5:8137/api/repeaters
```

It looks nothing up. It serves the cached lookups and RepeaterBook exports
TowerWitch has already found - the subscription is TowerWitch's to hold, not
this endpoint's to spend on behalf of whoever asks. Parsed rows are cached
against file mtime, so a lookup done while parked is picked up on the next
request without a restart.

To run it at boot, `systemd/towerwitch-repeaters.service` is a template:

```bash
sed -e "s|__USER__|$USER|g" -e "s|__DIR__|$PWD|g" \
    systemd/towerwitch-repeaters.service \
  | sudo tee /etc/systemd/system/towerwitch-repeaters.service >/dev/null
sudo systemctl enable --now towerwitch-repeaters
```

## Screenshots

*[Screenshots would go here showing the main interface, night mode, different tabs]*

## Hardware Compatibility

### Tested Platforms
- **Raspberry Pi 3B+/4** - Primary development platform
- **Linux Desktop** - Ubuntu, Debian, Fedora
- **Touch Displays** - 7" and larger recommended

### GPS Hardware
- **USB GPS dongles** (recommended)
- **HAT-based GPS** modules for Raspberry Pi
- **Built-in GPS** (laptops/tablets)

## Contributing

We welcome contributions! Areas where help is needed:

### Development
- **Kivy Version** - Help with TowerWitch-K mobile development
- **Feature Requests** - New bands, services, or capabilities
- **Bug Reports** - Testing and issue identification
- **Documentation** - User guides and tutorials

### Data Sources
- **Radio Reference API** - Premium live database access
- **CSV Files** - your own exports, kept locally in `data/` and never committed
  - `data/amateur_simplex.csv` - Amateur simplex frequencies (shipped; public)
  - `data/airport_frequencies.csv` - FAA airport frequencies (shipped; public)
- **Regional Files** - State-specific exports you make under your own accounts
- **Band Plans** - International frequency allocations
- **Emergency Services** - Local public safety frequencies

## License

Copyright (C) 2025-2026 Scott Peterson (KC9SP)

TowerWitch is free software: you may redistribute it and modify it under the
terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version. It is distributed in the hope that it will be useful, but WITHOUT ANY
WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A
PARTICULAR PURPOSE. See the [LICENSE](LICENSE) file for the full terms.

That licence covers TowerWitch's own code. It does not cover the Radio
Reference and RepeaterBook exports it reads, which are licensed to the account
that downloaded them - see *Your data, not ours* above.

## Support

### Quick Tips
- **GPS trouble of any kind?** `python3 gps_doctor.py` first. It watches gpsd
  for 15 s and says which link is broken - no gpsd, no receiver, receiver
  silent, no fix, position frozen, no heading - and what to do about it.
- **Position never moves, or sits on 0,0?** The doctor calls this "position
  frozen": gpsd is running the receiver in binary mode. Put `-b` in
  `GPSD_OPTIONS` (see GPS Configuration). `logs/towerwitch.log` says which
  driver gpsd activated; `NMEA0183` tracks, `u-blox` does not.
- **Slow Updates?** Normal behavior - updates every 25-35 seconds during motion for battery conservation
- **No Radio Reference Data?** The application runs; the public-safety and repeater tabs wait until you add your own exports to `data/`
- **Touch Screen Issues?** Use fullscreen mode (F11) for optimal mobile experience
- **Night Operations?** Night mode (Ctrl+N) preserves night vision with red-tinted display

### Keyboard Quick Reference
```
F11             - Fullscreen toggle
Escape          - Exit fullscreen  
Ctrl+N          - Night mode
Ctrl+R          - Refresh data
Ctrl+P/E        - Export PDF
Ctrl+1/2/3/4/5  - Switch tabs (Location/ARMER/SKYWARN/NOAA/Amateur)
Ctrl+Q/C        - Quit
```

### Community
- **Issues** - Report bugs via GitHub Issues
- **Discussions** - Feature requests and general discussion
- **Wiki** - Detailed documentation and tutorials

### Author
Developed for the amateur radio community with focus on emergency preparedness and mobile operation.

## Roadmap

### v1.x (PyQt5 - Current)
- [x] Core GPS and repeater functionality
- [x] Radio Reference API integration
- [x] Night mode and touch optimization
- [ ] Map integration
- [ ] Export capabilities

### v2.x (Kivy - Future)
- [ ] Native mobile interface
- [ ] Android APK deployment
- [ ] Enhanced touch gestures
- [ ] Offline map support
- [ ] Voice announcements

## Technical Details

### File Structure
```
TowerWitch/
├── TowerWitch-P.py                  # PyQt5 version (v1.0)
├── TowerWitch-K.py                  # Kivy version (v2.0 prototype)
├── towerwitch_config.ini            # Configuration file
├── towerwitch_config.ini.example    # Configuration template
├── data/                            # airport + simplex shipped; your own exports go here, ignored by git
├── radio_cache/                    # API response cache directory
├── custom_qt_style.py              # Custom PyQt5 styling
├── KIVY_ROADMAP.md                 # Kivy development roadmap
├── LICENSE                         # GPL v3.0 license
└── README.md                       # This file
```

### Architecture
- **Frontend** - PyQt5 (v1.x) with 5-tab interface and utilities dialog
- **GPS** - gpsd integration with motion-aware updates
- **API** - Radio Reference REST API with intelligent caching
- **Data** - JSON caching with INI configuration
- **Coordinates** - UTM/Maidenhead/MGRS conversion
- **UDP** - Configurable broadcasting with error handling
- **Export** - PDF generation with configurable tower count

### Performance
- **Startup** - ~3-5 seconds to full functionality
- **GPS Update** - 1Hz refresh rate
- **API Calls** - Intelligent caching minimizes requests
- **Memory** - ~50MB typical usage

---

**73s and happy mobile operation!** 📻

*TowerWitch - Because knowing where you are is half the battle.*
