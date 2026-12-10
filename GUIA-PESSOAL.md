# Minha BC-250 com Bazzite: guia passo a passo

Guia **pessoal** da minha BC-250: do Bazzite instalado até o ponto atual (dezembro de 2026), com o
que foi feito, por que foi feito, onde cada coisa está e como voltar atrás. Serve de roteiro para
reinstalar do zero e de apoio na hora de explicar a máquina em aula.

Os capítulos de `docs/` explicam cada tema em detalhe; aqui está a **sequência** e o **estado da
minha placa**.

---

## 0. Como a máquina está hoje

| Item | Estado |
|---|---|
| Placa | AMD BC-250 (APU "Oberon" do PS5, GPU Cyan Skillfish `gfx1013`), BIOS de fábrica **P3.00**, VRAM **512 MB** |
| Sistema | Bazzite **45** (`45.20261207`), imagem `ghcr.io/62fixolab/bazzite-bc250-patched-deck-40cu:latest`, kernel `7.3.6-ogc4.1` |
| Deploy de volta | Bazzite 44 (`44.20261012.1`) **fixado** (pinned) duas vezes |
| CPU | **8 núcleos / 16 threads** (unlock a cada boot a frio), teto 3500 MHz, `scale = -38`, limite 90 °C |
| GPU | **40 CUs** depois do boot, curva **REV2** 400–1850 MHz, throttle 75 °C |
| Emulador de PS5 | **KytyPS5-Native do MastaG (AppImage)**, um único Kyty no sistema, aberto direto pela biblioteca da Steam |
| Jogo de PS5 | `~/Games/PS5/GTAVIPS5.zar` (extraído do meu PS5), patches **60 FPS + 1080p**, roda **estável a 30 fps** |
| Monitoramento | painel web `http://192.168.3.137:8250` (celular/PC), código de acesso de 6 letras |
| Saída de vídeo | DisplayPort → projetor, 1080p 60 Hz |
| Controle | GameSir **G7 Pro** pelo dongle 2,4 GHz |
| Acesso remoto | SSH com chave, usuário `bigdan` |

> O IP muda conforme o roteador (já foi outro). Se o SSH ou o painel não abrirem, confira o IP novo
> em Configurações da Steam → Internet, ou no roteador.

---

## 1. Antes de instalar

1. **VRAM em 512 MB** na BIOS (menu de chipset). O Kyty precisa disso. Se a BIOS não mostrar a opção,
   o [bc250_memcfg](https://github.com/fanoush/bc250_memcfg) muda sem gravar BIOS.
2. **Vídeo:** a BC-250 só tem **DisplayPort**. Para projetor/TV HDMI, adaptador **ativo**.
   Monitor que desliga o DisplayPort no boot dá tela preta (cap. 7 dos `docs/`): tire e recoloque o cabo.
3. **Não mexer na BIOS** (BIOS modificada para 8 núcleos): o risco de brick não compensa. O script
   faz o mesmo com um reboot extra de ~15 s ([cap. 8](docs/08-bios-e-cachyos.md)).
4. Pendrive de 8 GB+ e teclado só para a instalação.

---

## 2. Instalar o Bazzite

1. Baixar a ISO do Bazzite em <https://bazzite.gg>: GPU **AMD**, edição **Steam Gaming Mode / Deck**
   (entra direto no modo console).
2. Gravar no pendrive (Rufus ou balenaEtcher no Windows) e dar boot pela BC-250.
3. Instalar no SSD inteiro. Teclado **Português (Brasil)** (o boot ficou com `vconsole.keymap=br`).
4. Criar o usuário (`bigdan`) e a senha. **A senha do sudo é essa**: ela é pedida nas etapas com
   `sudo` deste guia.
5. Primeiro boot: entra no modo console. Fazer login na Steam e escolher o idioma
   (Configurações → Interface → Idioma → **Português do Brasil**). O Kyty usa esse idioma nos jogos.

### Trocar para a imagem da BC-250

O Bazzite comum não tem os ajustes da BC-250. No **modo área de trabalho** (Steam → Energia →
Mudar para a área de trabalho), abrir o **Konsole**:

```bash
rpm-ostree rebase ostree-image-signed:docker://ghcr.io/62fixolab/bazzite-bc250-patched-deck-40cu:latest
systemctl reboot
```

Para voltar do desktop ao modo console: ícone **Return to Gaming Mode** na área de trabalho.

---

## 3. Acesso pelo PC (SSH com chave)

Assim dá para configurar tudo do PC, sem teclado na BC-250. **Nunca** colar senha em chat ou arquivo.

Na BC-250 (Konsole):

```bash
sudo systemctl enable --now sshd
```

No PC (PowerShell), uma vez:

```powershell
ssh-keygen -t ed25519                 # Enter em tudo; cria a chave em ~\.ssh\id_ed25519
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh bigdan@192.168.3.137 "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
ssh bigdan@192.168.3.137              # da segunda vez em diante não pede senha
```

- Na primeira conexão o SSH mostra a "impressão digital" da BC-250: confirme com `yes`.
- Se um dia aparecer **aviso de mudança de identidade do host**, pare e descubra o motivo antes de
  continuar (reinstalação muda a chave; ataque também).
- Com o IP mudando, eu uso `-o HostKeyAlias=<ip>` para a chave ficar presa ao endereço certo.

---

## 4. Ferramentas da BC-250 (BC250 Control Center)

Instalado o [BC250 Control Center](https://github.com/movacx/bc250-control-center) (pacote local
`bc250-control-center-1.21.1-3`, aparece em `LocalPackages` no `rpm-ostree status`). Ele cria e
mantém os serviços:

| Serviço | Faz | Config |
|---|---|---|
| `bc250-core-unlock` | 8 núcleos (escreve no SMU e dá reboot a quente) | — |
| `bc250-smu-oc` | teto, undervolt e limite de temperatura da CPU | `/etc/bc250-smu-oc.conf` |
| `cyan-skillfish-governor-smu` | clock e tensão da GPU conforme a carga | `/etc/cyan-skillfish-governor-smu/config.toml` |
| `bc250-cu-live-manager` | 40 CUs depois do boot (UMR) | `/etc/bc250-cu-live-manager.conf` |

Também ficou em camada só o pacote `stress` (teste de CPU). Regra: **o mínimo possível em camada**.

O plugin Decky **BC250 Quick Access** mostra e controla tudo pelo menu rápido, **mas**:

> ⚠️ **Não aplicar perfil de GPU** no Quick Access nem no Control Center (sobrescreve a curva REV2).
> ⚠️ **Não usar "salvar tabela de boot"** (grava de novo o `UMR_INSTANCE`, que faz as 40 CUs falharem).

---

## 5. CPU: 8 núcleos e undervolt

- De fábrica: 6 núcleos / 12 threads. O `bc250-core-unlock` libera 8/16 **a cada boot a frio** e dá
  um reboot sozinho (~15 s). **Isso é normal**: ao ligar, a placa reinicia uma vez.
- `/etc/bc250-smu-oc.conf`:

```ini
[overclock]
frequency = 3500        # teto de boost (MHz)
scale = -38             # deslocamento da curva de tensão (−50 a 0); não é mV
max_temperature = 90    # limite de CPU e GPU (°C)
```

- O serviço aplica e termina ("inactive (dead)" é sucesso).
- Conferir: `nproc` → **16**; `journalctl -b -u bc250-smu-oc -o cat` → `Applying 3500 MHz @ Scale -38, 90°C`.
- Pendente (não testado): o **ACPI fix** dos 8 núcleos (cpufreq/cpuidle), para a CPU descansar parada.

Detalhes: [docs/02](docs/02-cpu-8-nucleos-e-undervolt.md).

---

## 6. GPU: 40 CUs e a correção do boot

- A GPU tem 40 CUs físicas; o driver liga 24. O `bc250-cu-live-manager` libera as 40 **depois do
  boot** com `BC250_WGP_MASKS=0x1f,0x1f,0x1f,0x1f` (5 WGPs × 4 arrays × 2 CUs).
- O driver **continua dizendo 24** (`dmesg`, Kyty). É esperado nesse método.

**O problema que tive:** as 40 CUs falhavam em 5 de 6 boots. Causa: a linha `UMR_INSTANCE=1` fixa
no config; a GPU às vezes é o DRI 0, às vezes o 1. **Correção** (já aplicada):

```bash
sudo sed -i '/^UMR_INSTANCE=/d' /etc/bc250-cu-live-manager.conf
```

Conferir: `journalctl -b -u bc250-cu-live-manager -o cat` → `dispatch registers updated (40/40 CUs target)`.

Detalhes: [docs/03](docs/03-gpu-40-cus-e-curva.md).

---

## 7. GPU: curva REV2 e o teste de estabilidade

Curva usada (`/etc/cyan-skillfish-governor-smu/config.toml`, cópia em
[configs/…/config.rev2.toml](configs/cyan-skillfish-governor-smu/config.rev2.toml)):

| MHz | 400 | 1000 | 1300 | 1500 | 1600 | 1700 | 1800 | 1850 |
|---|---|---|---|---|---|---|---|---|
| mV | 700 | 720 | 790 | 820 | 840 | 860 | 875 | 885 |

Faixa 400–1850 MHz, carga-alvo 0,50–0,65, throttle **75 °C** (volta aos 70), `set-method = "smu"`.

**Os congelamentos (dezembro):** a máquina travou inteira duas vezes no começo do jogo de PS5 em
1850 MHz. Testei um ajuste por vez com `~/BC-250/teste-estabilidade.sh` (versão genérica em
[scripts/](scripts/bc250-teste-estabilidade.sh)), jogando 15–50 min em cada:

| Teste | Resultado |
|---|---|
| GPU 1500 MHz, OC da CPU desligado | não travou |
| GPU 1500, OC ligado | não travou |
| GPU 1700, OC ligado | não travou |
| GPU 1850, OC ligado | não travou (completei uma missão) |

**Decisão:** ficar em **1850 MHz com o OC da CPU ligado**. Os dois congelamentos não se repetiram.
Para uma apresentação ao vivo, **1700 MHz** dá margem (≈8% a menos de pico):
`sudo bash ~/BC-250/teste-estabilidade.sh gpu 1700` e depois `restaurar`.

Congelou? Diferenciar:
- **Tudo parado, precisa do botão** → a máquina travou (clock/tensão). Investigar logo após religar
  (`journalctl -b -1`), porque o journal do Bazzite gira rápido.
- **O jogo fecha e volta para a Steam** (`exit=70` no log do Kyty) → bug do emulador, não da placa.

---

## 8. Opções do kernel e grupo `render` (para o Kyty)

Já aplicadas (aparecem em `rpm-ostree kargs`):

```bash
sudo rpm-ostree kargs --append-if-missing=ttm.pages_limit=3670016 \
  --append-if-missing=amdgpu.sched_policy=2 --append-if-missing=amdgpu.vm_update_mode=0 \
  --append-if-missing=amdgpu.cwsr_enable=0
grep -q '^render:' /etc/group || grep '^render:' /usr/lib/group | sudo tee -a /etc/group
sudo usermod -aG render "$USER"
systemctl reboot
```

- `ttm.pages_limit=3670016` → 14 GiB de GTT (jogos de PS5 com mais de 8 GiB).
- `sched_policy=2 vm_update_mode=0 cwsr_enable=0` → filas de GPU do Kyty (sem elas: tela preta).
- `amdgpu.bc250_cc_write_mode=3` também está na linha, mas o kernel do Bazzite **ignora**
  (`unknown parameter`). Inofensivo.
- O zswap está ligado (`zswap.enabled=1`, lz4, 25%); o instalador do helper do Kyty desligou o
  "shrinker" dele (`/etc/tmpfiles.d/kytyps5-zswap.conf`), como o MastaG recomenda.

---

## 9. Deploys fixados, atualização e limpeza

**Antes de qualquer mudança grande:**

```bash
rpm-ostree status          # o * é o que está rodando
sudo ostree admin pin 0    # fixa o atual
```

Os scripts de conferência ficam no clone deste repositório na BC-250 (uma vez:
`git clone https://github.com/hukachaga/BC-250-Bazzite ~/BC-250-Bazzite`; depois do repositório
privado, o clone pede login do GitHub, ou copie a pasta pelo SSH).

**Atualizar** (fiz 44 → 45 sem quebrar nada):

```bash
sudo ostree admin pin 0
rpm-ostree upgrade
flatpak update -y
systemctl reboot
bash ~/BC-250-Bazzite/scripts/bc250-check.sh   # 16 threads, 40 CUs OK, governor 400..=1850, nada falhando
```

Deu problema? Escolher o deploy anterior no **menu de boot**, ou `rpm-ostree rollback && systemctl reboot`.

**Limpeza** (já feita): runtimes Flatpak sem uso, journal antigo, `/etc/bc250-overclock.conf`
duplicado, sobras na lista de persistência. Ver [docs/05](docs/05-limpeza-e-atualizacao.md).

### Organização da home

Tudo da BC-250 ficou em **`~/BC-250/`** (nada lá é usado pelo sistema):

| Pasta/arquivo | O que é |
|---|---|
| `LEIA-ME.txt` | explica as pastas |
| `fontes/` | código dos ajustes (OC, 8 núcleos, 40 CUs, bc250-steamos, gfx1013-fix) |
| `backups/` | backups de configuração, saves, plugin antigo, atalhos (seção 15) |
| `relatorios/` | auditorias em texto |
| `arquivo-2026-10-16/` | tentativas antigas (live-repair, preflight, errno95). **Pode apagar** |
| `teste-estabilidade.sh` | o teste de GPU × undervolt |
| `art/` | ícone do jogo de PS5 usado no atalho |

Também foram apagados o build v1 do kernel (5,9 GB), o build v2 e as sobras do Diablo IV.

---

## 10. Decky e visual

Decky Loader (vem no Bazzite). Plugins hoje: **BC250 Quick Access**, **SteamGridDB** (capas dos
não-Steam), **PlayTime**, **playcount**. O plugin KytyPS5 do superkeka **foi removido** (seção 12).

- Idioma da interface: Configurações → Interface → Idioma.
- Temas de console: plugin **CSS Loader** (loja do Decky) → loja de temas. Teste um por vez.
- Sons: **Audio Loader**.

---

## 11. Painel de monitoramento

Painel web próprio (leitura apenas, sem sudo), roda como serviço do usuário:

```bash
cd ~/BC-250-Bazzite && bash monitor/install.sh    # mostra endereço e código
systemctl --user status bc250-monitor
```

- Abrir no celular: `http://192.168.3.137:8250` → digitar o código uma vez.
- Mostra: placa animada, CPU por thread, GPU (clock, faixa do governor, tensões, 40 CUs, helper do
  Kyty), RAM/GTT/VRAM, **armazenamento ao vivo** (usado/livre/total, leitura/escrita), todas as
  temperaturas com medidores, bomba, alertas.
- Trocar o código: apagar `~/.config/bc250-monitor/token` e `sessions`, depois
  `systemctl --user restart bc250-monitor`.
- Uso em teste de estabilidade: deixar aberto no celular; se travar, a última leitura fica na tela.

---

## 12. Emulador de PS5: KytyPS5-Native do MastaG

### Por que o do MastaG e não o plugin do superkeka

Usei primeiro o plugin Decky do superkeka. Troquei pelo **AppImage do MastaG** (galho `bc250`) porque:
- lê os **patches XML** do PS5 (o "VI-Patch"); o do plugin só lia JSON, então **nenhum patch era
  aplicado**;
- traz ajustes específicos por jogo (`title-defaults`), atualizações diárias e mais opções no menu;
- fica num arquivo só, e **só existe um Kyty** no modo console.

### Instalar (do zero)

No Konsole ou por SSH:

```bash
mkdir -p ~/Applications ~/Games/PS5
cd ~/Applications
# Baixar da release bc250-nightly mais recente de https://github.com/MastaG/KytyPS5-Native/releases:
#   KytyPS5-Native-x86_64.AppImage  e  KytyPS5-Native-x86_64.AppImage.sha256
sha256sum -c KytyPS5-Native-x86_64.AppImage.sha256     # tem de dar OK
chmod +x KytyPS5-Native-x86_64.AppImage
./KytyPS5-Native-x86_64.AppImage --install-helper      # pede a senha: helper kyty-lodhw + grupo render
./KytyPS5-Native-x86_64.AppImage --doctor              # confere tudo
```

- O AppImage fica **sempre** em `~/Applications/KytyPS5-Native-x86_64.AppImage`: o atalho da Steam
  aponta para ele.
- O helper `kyty-lodhw` é um serviço root (`/var/usrlocal/bin/kyty-lodhw`) que mexe em registradores
  da GPU. **Rodar `--install-helper` de novo a cada AppImage novo.**
- Aviso esperado do `--doctor` no Bazzite: `kernel not known to have explicit sync`.

### Colocar o jogo na Steam

Os jogos ficam em `~/Games/PS5` (arquivo `.zar` ou pasta com `eboot.bin`).

```bash
./KytyPS5-Native-x86_64.AppImage --add-shortcuts ~/Games/PS5 --dry-run   # ver antes
./KytyPS5-Native-x86_64.AppImage --add-shortcuts ~/Games/PS5             # fecha e reabre a Steam
```

Cria "Nome do jogo (PS5)" com capas, na coleção **KytyPS5**. Rodar de novo ao adicionar jogos.

**No meu caso** o atalho do GTA VI já existia (feito pelo plugin), então **reaproveitei**: mudei só o
programa que ele abre para o AppImage (script `~/BC-250/atalho-gta-appimage.py`). Assim mantive tempo
de jogo, capas e configuração do controle. Opções de inicialização do atalho:

```
"/home/bigdan/Games/PS5/GTAVIPS5.zar" --console-language=17
```

`--console-language=17` = português do Brasil no "PS5". O script do Kyty aceita ainda `--keep-steam`
(não fecha a Steam durante o jogo; gasta 2–3 GB a mais de RAM).

### Menu do Kyty dentro do jogo

**View (⧉) + Menu (≡) juntos** no G7 Pro (ou **F10** no teclado). O botão Guide/Home é da Steam.
- Direcional navega, **A** confirma, **B** volta.
- Lá ficam: patches, upscaler, geração de quadros, **Flip rate cap**.
- Mudança de patch ou de resolução só vale **depois de reiniciar o jogo**.
- A escolha fica salva por jogo em `~/.config/KytyPS5-Native/menu/<ID>`.

Fechar o jogo **pelo menu do Kyty** (saída limpa, `exit=0` no log).

### Patches (VI-Patch)

| Arquivo | Para quê |
|---|---|
| `~/.config/KytyPS5-Native/patches/PPSA38500.xml` | os patches (21 opções), vem do AppImage |
| `~/.config/KytyPS5-Native/patches/PPSA38500.xml.enabled` | os ligados, um nome por linha |
| `.PPSA38500.xml.shipped` | checksum: enquanto eu não editar o XML, ele **se atualiza sozinho** com o AppImage |

Ligados hoje: **60 FPS** e **1080p**. Opções úteis: 720p, No Vignette, No depth of field, No lens
flare, Skip intro logos, Close game fix, Weather fix. A versão do jogo tem de ser **01.002.001**.

Existe uma coleção maior (49 opções, presets de desempenho, contador de FPS) em
[Eizovoid/gta-vi-ps5-patches](https://github.com/Eizovoid/gta-vi-ps5-patches). Se eu trocar o XML por
ela, ele deixa de se atualizar sozinho. Por enquanto fico com o do MastaG.

### Desempenho medido (10/12, sessão de 28 min)

| Medida | Valor |
|---|---|
| Quadros na tela | **29,6/s** (cravado) |
| Quadros novos do jogo | **24–30/s** |
| Render | 1920×1080 |
| CPU | 16 threads (13 para o jogo) |
| Saída | `exit=0`, sem travar |

Por que 30:
1. O Kyty usa **Flip rate cap = On** para esse jogo (`KYTY_FLIP_RATE=1`: um quadro a cada 2 atualizações
   de 60 Hz = 30). Por isso o patch de 60 FPS "não aparece".
2. Mesmo assim o jogo cai para 24–26 em trechos: **não sobra GPU** para mais. Tirar a trava daria
   30–38 oscilando, mais calor e movimento menos uniforme. **Decisão: deixar como está.**
3. O kernel do Bazzite não tem dois recursos que o MastaG recomenda: interrupções de fim de quadro
   (EOP, amdgpu modificado) e explicit sync. Os dois existem no `linux-cachyos-bc250` (cap. 8). Isso
   não garante mais FPS.

### Cache de shaders: não faz diferença aqui

Liguei `--shader-cache` no script (sed no `~/.local/share/KytyPS5-Native/appimage/kytyps5-run.sh`,
original em `~/BC-250/backups/`), mas o cache **fica vazio**, e isso é o esperado: no modo *native*
os shaders do PS5 rodam **direto na GPU da BC-250** (mesmo chip). Não há tradução, logo não há o que
guardar. Uma atualização do AppImage desfaz o sed; **não precisa refazer**.

### Saves

Ficam em `~/.local/share/KytyPS5-Native/data/_SaveData/<ID>/` (troféus em `data/_Trophies/`).
São arquivos comuns: dá para copiar.

```bash
# backup
tar czf ~/BC-250/backups/kyty-saves-$(date +%Y%m%d-%H%M).tar.gz \
    -C ~/.local/share/KytyPS5-Native data/_SaveData data/_Trophies
tar tzf ~/BC-250/backups/kyty-saves-*.tar.gz | head     # conferir o conteúdo
# restaurar
tar xzf ~/BC-250/backups/kyty-saves-20261210-1131.tar.gz -C ~/.local/share/KytyPS5-Native
```

**Fazer backup antes de atualizar o Kyty.**

### Atualizar o Kyty

```bash
cd ~/Applications
mv KytyPS5-Native-x86_64.AppImage KytyPS5-Native-x86_64.AppImage.anterior
# baixar o novo AppImage + .sha256 da release mais recente
sha256sum -c KytyPS5-Native-x86_64.AppImage.sha256 && chmod +x KytyPS5-Native-x86_64.AppImage
./KytyPS5-Native-x86_64.AppImage --install-helper
```

O atalho continua funcionando (mesmo caminho). Se a versão nova der problema: voltar o `.anterior`
para o nome original e rodar `--install-helper` nele.

### Logs

`~/.local/share/KytyPS5-Native/logs/<ID>.log` (ex.: `PPSA38500.log`). Linhas úteis:
`Successfully applied cheat: …` (patch aplicado), `exit=0` (saída limpa), `exit=70` (o watchdog
fechou o jogo por erro de GPU do emulador).

### Limites do emulador (normal)

- `fragmentShaderBarycentric is unavailable`, `unknown-opcode MIMG:0xa0` → objetos/pessoas que
  aparecem atrasados ou errados.
- `GPU page fault … exit 70` → fecha o jogo e volta à Steam.
- Nada disso se corrige com configuração; depende de versões novas do Kyty.

---

## 13. Controle GameSir G7 Pro

| Situação | Como o Linux vê |
|---|---|
| Dongle 2,4 GHz (como uso hoje) | `3537:1022`, HID genérico, 15 botões; a Steam converte num controle Xbox 360 virtual |
| Outro modo do dongle | `3537:0575` "Xbox 360 Controller for Windows" (driver `xpad`): reconhecido certo em tudo |

O que descobri apertando todos os botões:
- **Botões traseiros repetem LT, RT, L3 e R3** (cópia no firmware): não servem de atalho próprio
  sem reprogramar no app GameSir.
- O **botão Home/Xbox não chega** pelo dongle nesse modo.
- Um botão manda a tecla **PrintScreen** pela interface de teclado do dongle.

Na prática:
- **Menu do Kyty:** View + Menu juntos (seção 12).
- **Sensibilidade para dirigir** (por jogo): no jogo, "…" → Configurações do controle → Editar
  layout → Joysticks → Joystick esquerdo → engrenagem → **Curva de resposta "Relaxada"**; ajustar
  zonas mortas se precisar.
- **Atalhos de teclado sem teclado:** o Steam Input faz um botão mandar uma tecla (F10, Esc…), com
  layout por jogo.

---

## 14. Outros jogos e decisões

- **Zelda Ocarina of Time (Lichii BC-250 v20):** roda de `~/Applications/Lichii-Isolated-v20` (não
  apagar: o emulador depende dela) com o lançador `~/Applications/lichii-bc250`. Saves e cheats
  preservados na limpeza.
- **Jogos de PC** (Proton): atalhos não-Steam (ex.: Resident Evil Requiem). **Battle.net** pelo
  Lutris em `~/Games/battlenet` (Diablo IV desinstalado e limpo).
- **Sunshine (jogar no portátil Android): decidi não instalar.** A BC-250 não tem compressão de vídeo
  por hardware (VA-API falha), então seria x264 na CPU: 2–4 threads a menos nos jogos pesados. Se
  mudar de ideia: `ujust setup-sunshine`, ou testar o **Steam Link** sem instalar nada.

---

## 15. Onde estão os backups (para voltar atrás)

| Backup | Volta o quê |
|---|---|
| Deploy Bazzite 44 fixado | o sistema inteiro (menu de boot ou `rpm-ostree rollback`) |
| `~/BC-250/backups/bc250-reconfig/` | as configs antes da reconfiguração de 08/12 |
| `~/BC-250/backups/teste-estabilidade/config.toml` | a curva do governor antes do teste |
| `~/BC-250/backups/kyty-saves-20261210-1131.tar.gz` | saves e troféus do Kyty |
| `~/BC-250/backups/plugin-superkeka-20261210/` | o plugin Decky do superkeka (plugin, dados, configurações) |
| `~/BC-250/backups/shortcuts.vdf.20261210-113823` | a lista de atalhos da Steam antes da troca |
| `~/BC-250/backups/kytyps5-run.sh.*.original` | os scripts do Kyty antes do sed do cache |
| `~/Applications/KytyPS5-Native-x86_64.AppImage.anterior` | o AppImage anterior |
| `~/.local/share/KytyPS5-Native/kyty/` | a instalação antiga do superkeka (105 MB); pode apagar quando quiser |

Voltar ao plugin do superkeka, se um dia precisar: `sudo mv` a pasta `plugin` de volta para
`~/homebrew/plugins/KytyPS5-Native`, `data` e `settings` para `~/homebrew/data|settings/KytyPS5-Native`,
`sudo systemctl restart plugin_loader`, restaurar o `shortcuts.vdf` com a Steam fechada e rodar o
"Install" do plugin (ele reinstala o helper dele).

---

## 16. Checklist rápido (depois de ligar ou atualizar)

```bash
bash ~/BC-250-Bazzite/scripts/bc250-check.sh
```

- [ ] `nproc` = 16
- [ ] 40 CUs: `dispatch registers updated (40/40 CUs target)`
- [ ] governor ativo, faixa `400..=1850`
- [ ] `bc250-smu-oc`: `Applying 3500 MHz @ Scale -38, 90°C`
- [ ] `systemctl is-active kyty-lodhw` = active
- [ ] painel abre no celular
- [ ] `UMR_INSTANCE` **não** voltou no `/etc/bc250-cu-live-manager.conf`

---

## 17. Para explicar em aula (pontos-chave)

- **A BC-250 é o chip do PS5** (APU Oberon) vendido para mineração: 8 núcleos Zen 2 e GPU RDNA
  (gfx1013) com memória GDDR6 **compartilhada** entre CPU e GPU (16 GB).
- **Por que dá para "rodar PS5"**: no modo *native* do Kyty, o código de GPU do jogo roda **direto**
  na GPU da placa, sem tradução de shaders. Prova: o cache de shaders fica vazio.
- **O que o emulador ainda imita**: o sistema do PS5 em volta (memória, filas de comando,
  sincronização, chamadas de sistema). É aí que está o custo e os bugs (objetos faltando, `exit 70`).
- **Contraste com emuladores comuns** (Switch, PS3): lá o gargalo é traduzir CPU e GPU de outra
  arquitetura.
- **Hardware no limite**: destravar núcleos e CUs que vêm desligados de fábrica, undervolt, curva de
  tensão × clock, throttle por temperatura, e o teste científico de estabilidade (mudar uma variável
  por vez).
- **Resultado honesto**: 30 fps estáveis, render 1080p, sem travar; o limite vem do emulador e da
  GPU, não só de configuração.
- **Sistema imutável** (Bazzite/ostree): deploys fixados = "botão de voltar" do sistema inteiro.

---

## 18. Pendências

- ACPI fix dos 8 núcleos (cpufreq/cpuidle): não testado.
- Descobrir no manual/app GameSir como pôr o dongle no modo Xbox 360 (`3537:0575`) e reprogramar
  os botões traseiros.
- Apagar `~/BC-250/arquivo-2026-10-16/` e a instalação antiga do superkeka, quando quiser.
- Atualizar o capítulo 4 de `docs/` (ainda recomenda o plugin do superkeka no modo console).
