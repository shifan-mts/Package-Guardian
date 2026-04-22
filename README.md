# 🛡️ PackageGuardian — A Safe and Easy Ubuntu Package Manager

Welcome to **PackageGuardian**! If you are new to Linux or Ubuntu and feel nervous about installing, managing, or deleting software (packages), this tool is made just for you. 

PackageGuardian is a safety-first desktop app that helps you manage your system's software without the fear of accidentally breaking your system.

---

## 🌟 What Does This Tool Do? (Features)

Imagine having a smart assistant that watches over your computer's software. Here is what PackageGuardian can do for you:

### 📦 See Everything Installed (Package Scanner)
- It scans your computer and shows you a clean list of every program and file installed.
- You can easily see the name, version, when it was installed, and how much space it takes up.

### 🏷️ Easy-to-Understand Categories
Computers have a lot of behind-the-scenes software. We organize them so you know exactly what they are:
- **⚙️ Core System:** The heart of your computer. Do not touch these!
- **🔗 Dependencies:** Helpers installed automatically to make your apps work.
- **👤 User Installed:** Apps you decided to install yourself.
- **🗑️ Orphans:** Leftover helpers from apps you already removed. These are safe to clean up.

### 🌳 See How Things Connect (Dependency Visualization)
- Programs often rely on other programs to work. This feature shows you a "family tree" of how your software is connected.
- It will warn you if removing one app will break another.

### 🧪 "What If?" Mode (Safe Removal Simulation)
- Before you remove anything, PackageGuardian runs a **safe simulation** (zero risk).
- It tells you exactly what will happen and how much space you will get back.
- It gives you a **Risk Level:** 🔴 HIGH (dangerous) / 🟡 MEDIUM / 🟢 LOW (safe).

### 🛡️ Unbreakable Protection System
- It is impossible to accidentally ruin your computer with this app. 
- Core system files are locked and cannot be removed.

### 🧹 Spring Cleaning (Cleanup Suggestions)
- Finds those "Orphan" packages (leftovers) and unused large files.
- Guides you safely on how to free up space.

---

## 🚀 How to Install and Use

Don't worry if you've never used the command line before. Just follow these simple steps!

### Option 1: Quick Install (Recommended)
Open your **Terminal** (you can search for it in your apps) and copy-paste these commands, one by one, hitting Enter after each:

```bash
# 1. Download the tool (Make sure to grab the right link!)
git clone https://github.com/yourusername/pkg_guardian.git

# 2. Go into the folder
cd pkg_guardian

# 3. Run the installer
bash install.sh
```
*(Note: Replace the github link above with the actual link where you found this tool.)*

### Option 2: Run Without Installing
If you just want to try it without totally installing it, use these commands in the Terminal:

```bash
# 1. Install the necessary building blocks
sudo apt-get install python3-gi gir1.2-gtk-3.0

# 2. Start the app
python3 main.py
```

### What You Need to Run This
- An operating system based on Ubuntu or Debian (like Linux Mint or Pop!_OS)
- Your computer connected to the internet to download the initial files.

---

## 💡 How to Use PackageGuardian

Once you open the app, here is how you manage your computer like a pro:

1. **Browse Safely:** Look through the left panel to see your installed software. Use the search bar to find a specific app.
2. **Check Details:** Click on any package to see exactly what it is on the right panel.
3. **Simulate a Removal:** Think you don't need something? Click to simulate its removal. **Don't worry, nothing actually gets deleted yet!** Read the risk warning.
4. **Clean up:** If the risk is 🟢 LOW, follow the instructions the app gives you to safely remove the software and free up space.

---

## 🔮 Future Improvements

We are always looking to make PackageGuardian better! Some planned improvements include:
- **One-Click Cleaning:** An easier way to wipe out all leftovers with just one button press.
- **More Linux Versions:** Making this tool work on more than just Ubuntu.
- **Easy Install Button:** Giving the ability to *install* new apps directly from PackageGuardian, not just removing them.

---

## 💖 Peace of Mind Guarantee

Our promise to you:
- **Look but don't touch:** By default, this app only reads what is on your computer. It never changes anything without you saying so.
- **Simulation First:** It always double-checks the consequences before suggesting an action.
- **Offline Friendly:** Once you have it installed, it works entirely offline. No internet connection needed!

---

## 📝 License
MIT License — Free to use, modify, and share.
