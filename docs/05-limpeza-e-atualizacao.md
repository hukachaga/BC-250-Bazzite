# 5. Limpeza e atualização

## Atualizar

```bash
sudo ostree admin pin 0     # antes: fixe o deploy que está funcionando
rpm-ostree upgrade          # baixa a imagem nova; entra no próximo boot
flatpak update -y
systemctl reboot
```

Depois do boot, rode `bash scripts/bc250-check.sh` e confira: 16 threads, 40 CUs OK, governor ativo
com a faixa certa e nenhum serviço com falha.

Na placa testada, a atualização 44 → 45 (kernel 7.2.9 → 7.3.6, Mesa 26.3) manteve todos os serviços
da BC-250 funcionando sem mudança nenhuma.

A Steam se atualiza sozinha em qualquer distro. Para receber antes, ative o Steam Beta.

## Limpar

| O quê | Comando | Por quê |
|---|---|---|
| Runtimes Flatpak sem uso | `flatpak uninstall --unused` | sobram depois de desinstalar apps |
| Journal antigo | `sudo journalctl --vacuum-time=30d` | logs de meses ocupam espaço |
| Deploys antigos fixados | `sudo ostree admin pin --unpin <índice>` | cada deploy fixado ocupa vários GB |
| `/etc/bc250-overclock.conf` | apagar **se for idêntico** ao `/etc/bc250-smu-oc.conf` | cópia que nenhum serviço lê |
| Lista de persistência | tirar de `/etc/atomic-update.conf.d/bc250-power.conf` os caminhos que não existem | sobras de tentativas antigas (ex.: `bc250-cpufreq.service`, `bc250-acpi-heal.service`) |

A etapa 6 do `scripts/bc250-bazzite-setup.sh` faz tudo isso (menos desfixar deploys, que é escolha sua).

## Pacotes em camada

Mantenha o mínimo possível em camada (`rpm-ostree install`): cada pacote atrasa as atualizações e
pode quebrar um upgrade. Prefira Flatpak, Distrobox ou AppImage. Para ver o que está em camada:
`rpm-ostree status` (linhas `LayeredPackages` e `LocalPackages`).
