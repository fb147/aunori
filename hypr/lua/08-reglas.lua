-- SPDX-License-Identifier: GPL-3.0-or-later
-- Reglas de ventanas: diálogos y ventanas chicas flotan centradas; imagen en imagen se queda encima.
local reglas = {
    { name = "aunori-dialogos", match = { class = "^(org\\.pulseaudio\\.pavucontrol|nm-connection-editor|blueman-manager|xdg-desktop-portal-.*|org\\.freedesktop\\.impl\\.portal\\.desktop\\..*|org\\.kde\\.polkit-kde-authentication-agent-1|zenity|kdialog|org\\.kde\\.kdialog)$" },
      float = true, center = true },
    { name = "aunori-archivo", match = { title = "^(Abrir( archivo| archivos| carpeta)?|Guardar( como| archivo)?|Seleccionar( archivo| archivos| carpeta)?|Open( File| Files| Folder| Directory)?|Save( As| File)?|Select( File| Files| Folder)?|Choose( File| Files| Folder)?"
        .. "|Abrir( arquivo| arquivos| pasta)?|Salvar( como| arquivo)?|Selecionar( arquivo| arquivos| pasta)?"
        .. "|Apri( file| cartella)?|Salva( come| file)?|Seleziona( file| cartella)?"
        .. "|Открыть( файл| файлы| папку)?|Сохранить( как| файл)?|Выбрать( файл| файлы| папку)?)$" },
      float = true, center = true },
    -- nada que flote mide más que la pantalla menos la barra, el muelle y su aire (el sitio, en 11-flotantes)
    { name = "aunori-flota-cabe", match = { float = true }, max_size = { "monitor_w-24", "monitor_h-150" } },
    { name = "aunori-pip", match = { title = "^(Imagen en imagen|Picture-in-[Pp]icture|Картинка в картинке)$" }, float = true, pin = true },
    -- en mosaico, la petición de una app de abrir maximizada tapa a las demás: se ignora
    -- (Super + Shift + F maximiza a mano)
    { name = "aunori-sin-maximizar", match = { class = ".*" }, suppress_event = "maximize" },
    -- opacas siempre: video, juegos, gráficos donde importa el color y visores de imagen
    { name = "aunori-opacas", match = { class = "^(mpv|vlc|haruna|org\\.kde\\.haruna|celluloid|io\\.github\\.celluloid_player\\.Celluloid|steam_app_.*|gamescope|fortniteclient-win64-shipping\\.exe|gimp|gimp-.*|org\\.gimp\\.GIMP|krita|org\\.kde\\.krita|blender|org\\.blender\\.Blender|kdenlive|org\\.kde\\.kdenlive|inkscape|org\\.inkscape\\.Inkscape|obs|com\\.obsproject\\.Studio|darktable|org\\.darktable\\.Darktable|gwenview|org\\.kde\\.gwenview|org\\.gnome\\.Loupe|loupe|imv|feh|swayimg|ristretto|eog|org\\.gnome\\.eog)$" },
      opaque = true },
    { name = "aunori-pantalla-completa", match = { fullscreen = true }, opaque = true },
    -- las ventanas de apps son transparentes, sin desenfoque: lo de atrás se ve tal cual. Solo el vidrio
    -- del shell (capas aunori-*, 05-capas) y Ajustes, que es vidrio de Aunori, se desenfocan (03 §5.3)
    { name = "aunori-sin-desenfoque", match = { class = ".*" }, no_blur = true },
    -- Ajustes es una ventana de Quickshell que se acomoda en mosaico como cualquier app (05 §16;
    -- float = false explícito: una regla del mismo nombre se suma a la anterior, no la reemplaza);
    -- opacidad 1.0 override para que su vidrio QML controle la transparencia sin atenuar el texto.
    -- Su título es «Ajustes» en el idioma de Aunori (idiomas/*.json): van los cinco
    { name = "aunori-ajustes", match = { class = "^org\\.quickshell$", title = "^(Ajustes|Settings|Configurações|Impostazioni|Настройки)$" },
      float = false, opacity = "1.0 override 1.0 override", no_blur = false },
}
for _, r in ipairs(reglas) do
    local ok, err = pcall(hl.window_rule, r)
    if not ok then AUNORI.base.anotar("regla " .. r.name .. ": " .. tostring(err)) end
end
