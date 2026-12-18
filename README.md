
# Sway Config

A simple personal configuration for a Sway desktop, including Waybar, Rofi,
Kitty, Kanshi, Yazi, and Fish.

## Desktop Showcase

![Neovim and Kitty, Nord theme](screenshots/desktop_1.png)

*Neovim and Kitty, Nord theme*

![Calendar popup with example events](screenshots/desktop_2.png)

*Calendar popup with example events*

![Rofi launcher](screenshots/desktop_3.png)

*Rofi launcher*

## Included

- Sway keybindings, gaps, window rules, idle locking, and screenshot tools
- Waybar with workspaces, clock, volume, CPU, memory, battery, and tray modules
- Rofi application launcher with custom themes
- Calendar popup for the Waybar clock, with events from GNOME Calendar
- `theme` script that switches colors across all of the apps below
- Kitty terminal
- Swaync notifications and Gtklock lock screen styling
- Kanshi profiles for laptop and external monitor layouts
- Yazi file manager theme and configuration
- Fish shell aliases, tmux config, and tmux session scripts
- Volume controls with desktop notifications

## Requirements

Install Sway and the tools referenced by the configuration:

```text
sway waybar rofi-wayland kitty kanshi swayidle gtklock swaync
grim slurp wayfreeze wl-clipboard imagemagick brightnessctl
pulseaudio-utils network-manager-applet pavucontrol thunar libnotify
fish starship eza yazi tmux fzf
python3-gobject gtk-layer-shell evolution-data-server
```

Package names may differ between Linux distributions. A JetBrainsMono Nerd Font
and the Papirus icon theme are also recommended.

## Installation

Clone the repository, then move the configuration files into `~/.config`:

```sh
git clone <repository-url> ~/sway-config

mkdir -p ~/.config/fish ~/.local/bin ~/.local/scripts

mv ~/sway-config/sway ~/.config/sway
mv ~/sway-config/waybar ~/.config/waybar
mv ~/sway-config/rofi ~/.config/rofi
mv ~/sway-config/kitty ~/.config/kitty
mv ~/sway-config/kanshi ~/.config/kanshi
mv ~/sway-config/yazi ~/.config/yazi
mv ~/sway-config/config.fish ~/.config/fish/config.fish
mv ~/sway-config/swaync ~/.config/swaync
mv ~/sway-config/gtklock ~/.config/gtklock
mv ~/sway-config/themes ~/.config/themes
mv ~/sway-config/.tmux.conf ~/.tmux.conf
mv ~/sway-config/theme ~/.local/bin/theme
mv ~/sway-config/tmux-sessionizer ~/sway-config/tmux-sessions ~/.local/scripts/

# generates ~/.config/themes/current, which the other configs include
~/.local/bin/theme kanagawa
```

Back up or remove existing files at those locations before moving the configs.

## Customization

Before using the configuration, review these machine-specific settings:

- Replace the hard-coded `/home/exwadia` paths if your username is different
  (`grep -rn /home/exwadia ~/.config`).
- Adjust the output names, resolutions, and positions in `kanshi/config` for your
  monitors. Use `swaymsg -t get_outputs` to find them.
- Update the wallpaper path in `sway/config`, and the `wallpaper` line in
  `themes/palettes/*.conf` where there is one (catppuccin-mocha, everforest, gruvbox, nord, onedark, tokyonight). The images are
  not in this repository, and `theme` stops if one is missing.
- Review the application-to-workspace rules in `sway/config`.

Reload Sway with `Super+Shift+C` after making changes.

## Main Shortcuts

| Shortcut | Action |
| --- | --- |
| `Super+Enter` | Open Kitty |
| `Super+R` | Open Rofi |
| `Super+E` | Open Thunar |
| `Super+Q` | Close the focused window |
| `Super+C` | Toggle the calendar popup |
| `Super+1-0` | Switch workspace |
| `Super+Shift+1-0` | Move a window to a workspace |
| `Super+Z/X/D` | Switch to workspace 7/8/9 (add `Shift` to move a window) |
| ``Super+` `` | Switch to the previous workspace |
| `Super+Shift+T` | Switch theme |
| `Super+Shift+S` | Copy a region screenshot |
| `Super+Ctrl+Shift+S` | Save and copy a region screenshot |
| `Super+Shift+P` | Pick a screen color |
| `Super+Ctrl+L` | Lock the screen |
| `Super+F` | Toggle fullscreen |
| `Super+Shift+Space` | Toggle floating mode |
