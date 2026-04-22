#!/bin/bash
# PackageGuardian Installer for Ubuntu
# Run with: bash install.sh

set -e

INSTALL_DIR="/opt/pkg_guardian"
DESKTOP_FILE="$HOME/.local/share/applications/pkg_guardian.desktop"

echo "🛡️  PackageGuardian Installer"
echo "================================"

# Check Ubuntu
if ! command -v apt &> /dev/null; then
    echo "❌ Error: This application requires Ubuntu/Debian with apt."
    exit 1
fi

# Install Python dependencies
echo "📦 Installing dependencies..."
sudo apt-get update -q
sudo apt-get install -y \
    python3 \
    python3-gi \
    python3-gi-cairo \
    gir1.2-gtk-3.0 \
    gir1.2-gdk-3.0 \
    gir1.2-gdkpixbuf-2.0 \
    apt-utils \
    2>&1 | grep -E "(installed|already)"

# Copy application files
echo "📁 Installing application to $INSTALL_DIR..."
sudo mkdir -p "$INSTALL_DIR"
sudo cp -r . "$INSTALL_DIR/"
sudo chmod +x "$INSTALL_DIR/main.py"

# Create launcher script
sudo tee /usr/local/bin/pkg-guardian > /dev/null << 'EOF'
#!/bin/bash
python3 /opt/pkg_guardian/main.py "$@"
EOF
sudo chmod +x /usr/local/bin/pkg-guardian

# Update desktop file with correct path
mkdir -p "$(dirname $DESKTOP_FILE)"
sed "s|/opt/pkg_guardian|$INSTALL_DIR|g" pkg_guardian.desktop > "$DESKTOP_FILE"
chmod +x "$DESKTOP_FILE"
update-desktop-database "$HOME/.local/share/applications/" 2>/dev/null || true

echo ""
echo "✅ PackageGuardian installed successfully!"
echo ""
echo "Launch options:"
echo "  • Terminal:       pkg-guardian"
echo "  • App menu:       Search for 'PackageGuardian'"
echo "  • Direct:         python3 $INSTALL_DIR/main.py"
echo ""
echo "⚠️  Note: Some features require read access to apt/dpkg."
echo "   For full functionality, the app may prompt for sudo when scanning."
