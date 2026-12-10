# 6. Decky, plugins e visual de console

O [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) acrescenta plugins ao menu rápido
(botão "…") do modo console. Plugins úteis na BC-250:

| Plugin | Para quê |
|---|---|
| **BC250 Quick Access** | perfis de CPU/GPU, CUs e status da placa pelo menu rápido. ⚠️ Não aplique perfil de GPU por cima da curva REV2 nem use "salvar tabela de boot" sem conferir o `UMR_INSTANCE` (capítulo 3) |
| **KytyPS5-Native** (opcional) | alternativa ao AppImage para o emulador de PS5; use um ou outro, nunca os dois (capítulo 4) |
| **SteamGridDB** | capas, logos e fundos bonitos para jogos não-Steam (emuladores, PS5) |
| **PlayTime** | tempo jogado, inclusive de jogos não-Steam |
| **CSS Loader** ([DeckThemes/SDH-CssLoader](https://github.com/DeckThemes/SDH-CssLoader)) | temas para a interface da Steam: cores, menus, cara de console |
| **Audio Loader** ([DeckThemes/SDH-AudioLoader](https://github.com/DeckThemes/SDH-AudioLoader)) | sons de menu e música de fundo na interface |

Dicas para o visual de console:

- Com o **CSS Loader**, procure temas na loja dele (aba de temas). Teste um por vez: algumas
  atualizações da Steam quebram temas até o autor atualizar.
- Com o **SteamGridDB**, cada jogo não-Steam ganha capa vertical, banner e logo, o que muda muito a
  cara da biblioteca.
- O **Audio Loader** com um pacote de sons de console completa o efeito.

Os plugins da loja do Decky se atualizam pelo próprio Decky. Plugins instalados por ZIP se atualizam
sozinhos ou por um ZIP novo, conforme o plugin.
