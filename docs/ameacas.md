# Modelo de ameaças (resumo)

| Ameaça | Impacto | Mitigação no desenho |
|---|---|---|
| Leitura errada gera alerta/consulta sobre terceiro | injustiça, custo, descrédito | votação temporal + confiança mínima; incerta não consulta nem alerta; recorte sempre visível para conferência humana |
| Chave BYOK vazada do aparelho/repo | gasto indevido no provedor | chave só no cofre do aparelho; nunca no Git/log; teto de custo; teste de conexão sem exibir a chave |
| Base local de placas exposta | privacidade de terceiros | armazenamento privado do app, retenção curta, exclusão total, exportação explícita |
| Modelo/dataset com licença incompatível | risco jurídico e remoção do projeto | auditoria prévia, registro em `models/REGISTRY.md`, pesos fora do Git |
| Velocidade estimada tratada como radar | multa indevida, uso abusivo | aviso permanente, margem exibida, sem emissão de autuação, documentação clara |
| Provedor retorna dado errado/desatualizado | decisão errada do usuário | fonte e instante exibidos; resultado é "retorno do provedor", não verdade oficial |
| Uso para perseguição/monitoramento | dano a pessoas | sem conta/nuvem, sem compartilhamento de base, usos recusados documentados |
| Dependência comprometida | supply chain | CI com verificação, dependabot, revisão de procedência, secret scanning e push protection |
