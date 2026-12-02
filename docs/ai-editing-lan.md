# Editor web na LAN com edição automática

O produto principal é o Editor no navegador, servido por um computador na LAN.
A instalação é só o primeiro passo. O fluxo de edição deve oferecer tanto
controle manual completo quanto um rascunho automático editável:

1. Importar o vídeo no Editor e colocá-lo na timeline.
2. Escolher uma primeira edição ou descrever o resultado desejado.
3. Revisar o plano e aplicar ao projeto sem alterar a mídia original.
4. Ajustar à mão os cortes, volumes, enquadramento, legendas e camadas.
5. Exportar e reabrir o projeto editável, inclusive em outro cliente da LAN.

## Primeira fatia: cortes e legendas

Em **IA & Automação**, escolha **Montar primeira edição · cortes e legendas**
e depois **Aplicar plano**. O preset tem duas etapas: Auto Cut com perfil
equilibrado e transcrição da timeline já cortada. Gera uma faixa de texto
editável em português. Não precisa configurar um modelo de chat para montar
esse preset. A transcrição tenta a CPU do host LAN (com token LAN configurado)
e pode usar Whisper no navegador como alternativa. Não envia o vídeo ou a
transcrição a um provedor de chat. Mantenha a aba aberta e não altere a
timeline enquanto o plano roda.

Os modelos de chat configurados também podem sugerir a nova ação de gerar
legendas para pedidos livres, mas a criação acontece no próprio Editor. O
comando de estilo de legendas continua separado e não cria texto.

## Próxima entrega prioritária

- Adicionar ajustes de áudio e zoom como operações editáveis, validadas e
  sincronizadas com a timeline após os cortes.
- Usar a fala com timestamps para sugerir visuais. Separar geração de uma
  imagem/arte da composição e do encaixe no vídeo pelo HyperFrames; uma
  camada de texto simples não equivale a imagem gerada.
- Validar ponta a ponta pela LAN com um vídeo em português: cortes sem
  cortar a fala, legendas sincronizadas, ajuste manual e exportação.
  Incluir 16:9, 9:16 e reabertura no celular. Não considerar o fluxo completo
  antes dessa validação.
