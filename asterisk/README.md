# Asterisk Integration

Telephony integration for VoxBridge using local Asterisk PBX.

## Prerequisites

1. **Install Asterisk:**
   ```bash
   # Ubuntu/Debian
   sudo apt-get install asterisk
   
   # macOS
   brew install asterisk
   
   # Windows
   # Download from https://www.asterisk.org/downloads
   ```

2. **Install Python dependencies:**
   ```bash
   pip install requests
   ```

## Setup

### 1. Configure Asterisk

1. **Copy dialplan:**
   ```bash
   sudo cp asterisk/extensions.conf /etc/asterisk/extensions_voxbridge.conf
   ```

2. **Include in main dialplan:**
   Edit `/etc/asterisk/extensions.conf` and add:
   ```
   #include "extensions_voxbridge.conf"
   ```

3. **Configure SIP (if using softphone):**
   Edit `/etc/asterisk/sip.conf`:
   ```
   [general]
   context=default
   allowguest=no
   
   [1000]
   type=friend
   host=dynamic
   secret=yourpassword
   context=voxbridge
   ```

4. **Reload Asterisk:**
   ```bash
   sudo asterisk -rx "dialplan reload"
   sudo asterisk -rx "sip reload"
   ```

### 2. Setup AGI Bridge

1. **Make AGI script executable:**
   ```bash
   chmod +x asterisk/agi_bridge.py
   ```

2. **Configure AGI in Asterisk:**
   Edit `/etc/asterisk/asterisk.conf`:
   ```
   [options]
   agidir=/path/to/voxbridge/asterisk
   ```

3. **Or use full path in dialplan:**
   ```
   same => n,AGI(/full/path/to/voxbridge/asterisk/agi_bridge.py)
   ```

### 3. Start Services

1. **Start VoxBridge API:**
   ```bash
   uvicorn api.app:app --host 0.0.0.0 --port 8000
   ```

2. **Start Asterisk:**
   ```bash
   sudo systemctl start asterisk
   # or
   sudo asterisk -vvv
   ```

## Usage

### Softphone Setup

1. **Install softphone:**
   - Zoiper: https://www.zoiper.com
   - Linphone: https://www.linphone.org
   - X-Lite: https://www.counterpath.com/x-lite

2. **Configure SIP account:**
   - Server: Your Asterisk IP
   - Username: 1000 (or configured username)
   - Password: yourpassword
   - Port: 5060

3. **Make a call:**
   - Dial extension `100` for full pipeline
   - Dial extension `101` for record and process
   - Dial extension `103` for transcribe only

### Testing

1. **Test AGI script directly:**
   ```bash
   python asterisk/agi_bridge.py
   ```

2. **Test API endpoint:**
   ```bash
   curl -X POST -F "file=@test.wav" http://localhost:8000/process_audio -o output.wav
   ```

3. **Check Asterisk logs:**
   ```bash
   tail -f /var/log/asterisk/full
   ```

## Troubleshooting

### AGI Script Not Found

- Check file permissions: `chmod +x agi_bridge.py`
- Use full path in dialplan
- Check `agidir` in `asterisk.conf`

### API Connection Failed

- Verify VoxBridge API is running: `curl http://localhost:8000/health`
- Check firewall settings
- Verify `VOXBRIDGE_API_URL` in AGI script

### No Audio Recorded

- Check Asterisk audio configuration
- Verify microphone/sound card setup
- Check file permissions in `/tmp`

### SIP Registration Failed

- Check `sip.conf` configuration
- Verify network connectivity
- Check Asterisk logs: `asterisk -rvvv`

## Alternative: REST API Integration

Instead of AGI, you can use Asterisk's HTTP/REST integration:

1. **Install Asterisk REST API module:**
   ```bash
   # Usually included in modern Asterisk
   ```

2. **Use AMI (Asterisk Manager Interface):**
   - More flexible than AGI
   - Better for production
   - See Asterisk AMI documentation

3. **Use ARI (Asterisk REST Interface):**
   - Modern REST API
   - Better for web applications
   - See Asterisk ARI documentation

## Cloud Alternative: Twilio

For cloud-based telephony (paid service):

1. Sign up for Twilio account
2. Get phone number
3. Configure webhook to VoxBridge API
4. Update API to handle Twilio webhooks

See Twilio documentation for details.

