# 8. BIOS modificada e CachyOS: vale a pena?

## BIOS que destrava os 8 núcleos sem script

**Não existe BIOS oficial que faça isso.** As que fazem são modificadas pela comunidade:

| BIOS | Base | Observação |
|---|---|---|
| `BC250_P5clv_8core_v2.ROM` ([GabriWar](https://github.com/GabriWar/bc250-core-cu-unlock/tree/master/bios)) | P5.00_clv | opção *Unlock CPU Cores*, desligada por padrão; abre menus ocultos |
| MeiMeiDXE-T-v2 ([Forbidden-Darkness](https://github.com/Forbidden-Darkness/AMD-BC-250-UEFI-v2.2-Firmware-Menu-Script)) | P3.00 + menu chipset | apontada como a de maior risco; há relato de placa sem boot depois de gravar |
| RescueMei DXE v2/v3 | não informado | inclui tabelas ACPI do fix, segundo o wiki da comunidade |

O que elas **não** fazem: não liberam as 40 CUs e apagam as configurações da BIOS ao gravar (a VRAM
de 512 MB tem de ser refeita).

**Antes de gravar qualquer BIOS:** tenha um **gravador SPI** (CH347, ou CH341A de 3,3 V; evite o
CH341A preto de 5 V) com garra SOIC-8, e duas cópias da BIOS atual guardadas fora da placa. Uma
gravação que falha deixa a placa sem imagem, e só o gravador recupera.

**Ganho real:** some o reboot extra de ~15 s ao ligar. Sem gravador, o risco não compensa: o script
do capítulo 2 faz o mesmo com risco quase zero.

Referências: [AMD BC250 Documentation – BIOS](https://elektricm.github.io/amd-bc250-docs/bios/flashing/),
[BC-250 Hub – BIOS & Firmware](https://bc-250.com/wiki?article=bios%2F02-bios-and-firmware).

## CachyOS em vez de Bazzite

| Ponto | Bazzite | CachyOS + [linux-cachyos-bc250](https://github.com/MastaG/linux-cachyos-bc250) |
|---|---|---|
| 40 CUs | UMR depois do boot; o driver vê 24 | `amdgpu.bc250_cc_write_mode=3`: o driver vê **40 desde o boot** |
| Explicit sync (KytyPS5) | não tem: pequenos travamentos ao carregar | tem |
| Sensores de VRM e da memória GDDR6 | não (módulos `bc250_vrm` / `bc250_memory` ausentes) | sim, no kernel bc250 |
| Modo console | pronto (`bazzite-deck`) | precisa montar a sessão gamescope |
| Voltar atrás | deploys do ostree, muito fácil | snapshots btrfs, se você configurar |
| Instalação | imagem pronta | manual ([renatas1m03s/CachyOS-on-BC250](https://github.com/renatas1m03s/CachyOS-on-BC250)) |

**Resumo:**

- Foco em **jogar pela Steam no modo console**: o Bazzite é mais cômodo e seguro.
- Foco no **KytyPS5** ou em **computação com 40 CUs**: o CachyOS com o kernel bc250 é o caminho
  mais completo.
- Se for trocar: **sistema ou BIOS, nunca os dois ao mesmo tempo**. Se algo travar, você precisa
  saber qual mudança causou.
