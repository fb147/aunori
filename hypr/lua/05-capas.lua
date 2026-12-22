-- SPDX-License-Identifier: GPL-3.0-or-later
-- Capas del shell (03 §5.3, 04 §8.3):
--   aunori-<superficie>   la anima QML: Hyprland no la anima (no_anim), con desenfoque
--   aunori-banners        avisos: los anima QML (bajan desde la barra y se asientan), como al resto
--   aunori-vista          vista de grupos (fade)
--   aunori-fondo          el fondo y la penumbra de antes de bloquearse: sin animar y sin desenfoque
local C = {}

function C.aplicar()
    hl.layer_rule({ name = "aunori-qml", match = { namespace = "^aunori-[a-z-]+$" },
                    no_anim = true, blur = true, ignore_alpha = 0.20 })
    hl.layer_rule({ name = "aunori-fondo", match = { namespace = "^aunori-(fondo|penumbra)$" }, blur = false })
    hl.layer_rule({ name = "aunori-banners", match = { namespace = "^aunori-banners$" },
                    no_anim = true, blur = true, ignore_alpha = 0.20 })
    hl.layer_rule({ name = "aunori-vista", match = { namespace = "^aunori-vista$" },
                    no_anim = false, animation = "fade", blur = true, ignore_alpha = 0.20 })
end

AUNORI.capas = C
C.aplicar()
