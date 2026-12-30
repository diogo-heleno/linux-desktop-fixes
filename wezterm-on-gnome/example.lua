local wezterm = require 'wezterm'
local act = wezterm.action
local config = wezterm.config_builder()

-- GNOME on Wayland gives no title bar: buttons in the tab bar, drag by the tab bar, resize by the edges
config.window_decorations = 'INTEGRATED_BUTTONS|RESIZE'
config.integrated_title_button_style = 'Gnome'

-- letters drawn with the colour of the subpixels, as Windows does
config.freetype_load_target = 'Light'
config.freetype_render_target = 'HorizontalLcd'

config.keys = {
  -- with something selected Ctrl+C copies; with nothing, it goes to the program
  { key = 'c', mods = 'CTRL', action = wezterm.action_callback(function(window, pane)
      local selected = window:get_selection_text_for_pane(pane)
      if selected and selected ~= '' then
        window:perform_action(act.CopyTo 'ClipboardAndPrimarySelection', pane)
      else
        window:perform_action(act.SendKey { key = 'c', mods = 'CTRL' }, pane)
      end
    end) },
  { key = 'v', mods = 'CTRL', action = act.PasteFrom 'Clipboard' },
  { key = 'Insert', mods = 'SHIFT', action = act.PasteFrom 'Clipboard' },
}

return config
