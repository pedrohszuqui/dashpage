# Viveiro Ramires — Dashpage

Central de dashboards operacionais e gerenciais do **Viveiro Ramires**, publicada no **GitHub Pages** seguindo o **Sistema de Design v2.0** da marca.

- **Portal ao vivo:** https://pedrohszuqui.github.io/dashpage/
- **Repositório:** https://github.com/pedrohszuqui/dashpage

## Como funciona

Todos os dashboards `.html` ficam diretamente na raiz do repositório. O portal [`index.html`](index.html) lê automaticamente o catálogo gerado em `dashboards.json` e `assets/dashboards-data.js`, oferecendo:

- Cartões com identidade visual **Viveiro Ramires** (paleta verde-eucalipto `#008F3D`, floresta `#0A2416`, terracota `#B9563F`, colchetes cinéticos em L, Space Grotesk + IBM Plex Sans/Mono), com suporte a modo claro e modo escuro.
- **Harmonização automática na publicação:** ao rodar `.\scripts\update.ps1`, o `build_manifest.py` alinha automaticamente cada dashboard `.html` com o tema claro/escuro, responsividade mobile e barra de navegação compartilhada do portal (`assets/dashboard-theme.css` e `assets/dashboard-shell.js`).
- **Instalável como PWA** (Android, iOS, Windows e macOS) com `manifest.webmanifest`, ícones adaptáveis e `sw.js` em estratégia *Network-First* (sempre exibe dashboards atualizados quando online e funciona offline no campo).
- Filtro por frente operacional e busca instantânea por nome, setor ou período.
- Visualização rápida integrada (modal com seletor entre dashboards) e abertura em tela cheia.
- Botão de cópia rápida do link direto de cada painel.

## Como atualizar os dashboards

1. Substitua ou adicione arquivos `.html` de dashboard na pasta `c:\claude test\dashpage`.
2. Execute o script de atualização (ou peça ao assistente a partir desta pasta para atualizar o `dashpage`):

```powershell
.\scripts\update.ps1
```

Ou com mensagem personalizada:

```powershell
.\scripts\update.ps1 -Message "Atualizar dashboards de Janeiro/2027"
```

Para testar apenas a geração local do catálogo sem enviar ao GitHub:

```powershell
.\scripts\update.ps1 -DryRun
```

## Estrutura do projeto

```text
dashpage/
├── index.html                  # Portal principal (identidade Viveiro Ramires v2.0)
├── dashboards.json             # Manifesto auto-gerado dos painéis publicados
├── .nojekyll                   # Entrega estática direta no GitHub Pages
├── assets/
│   ├── logo_viveiro.jpeg       # Logotipo Viveiro Ramires
│   ├── favicon.svg             # Símbolo vetorial Viveiro Ramires
│   └── dashboards-data.js      # Fallback local (permite abrir index.html offline)
├── scripts/
│   ├── build_manifest.py       # Escaneia *.html e atualiza o catálogo
│   └── update.ps1              # Atualiza catálogo, faz commit e push para GitHub Pages
└── *.html                      # Dashboards gerados (Painel Gerencial, Inventário, Produção, etc.)
```
