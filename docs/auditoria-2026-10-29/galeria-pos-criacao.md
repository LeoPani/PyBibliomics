# Salvar o mapa depois da criação — diagnóstico anterior

30/10/2026. O botão de salvamento existe apenas dentro de um painel do aplicativo.
O fluxo principal abre o Sigma no navegador, cujo mapa oferece Resetar e Exportar
PNG, mas não Salvar na galeria. Assim, a ação esperada pelo usuário não está no
lugar onde ele trabalha. Gravidade de uso: média. O salvamento existente também
usa segundos no nome e não registra câmera, modo e linha do tempo da vista.

Decisão: oferecer salvamento no próprio mapa, reutilizar o mesmo gravador para a
ação desktop e conservar uma cópia autossuficiente para reabertura offline.
Salvar uma aba anterior não pode guardar por engano a rede mais recente. O pacote
do Mac em execução não será encerrado automaticamente; dados de teste são sintéticos.
