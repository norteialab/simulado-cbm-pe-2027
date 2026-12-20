# YouTube Data API em 5 passos

1. Entre no [Google Cloud Console](https://console.cloud.google.com/) com `contato.norteialab@gmail.com`. No seletor superior, crie ou escolha o projeto da Norteia Lab.
2. Abra [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) e clique em **Ativar**.
3. Em [Google Auth Platform](https://console.cloud.google.com/auth/overview), clique em **Começar**. Preencha o nome do app e os e-mails de suporte e contato. Escolha **Externo** em **Público-alvo** e adicione `contato.norteialab@gmail.com` à lista de usuários de teste enquanto o app estiver em teste.
4. Em [Clientes](https://console.cloud.google.com/auth/clients), clique em **Criar cliente**, escolha **Aplicativo para computador** e dê um nome ao cliente. Clique em **Criar** e **Baixar JSON**.
5. Na raiz do repositório, crie a pasta com `mkdir -p -m 700 automacoes/secrets` e salve o download como `automacoes/secrets/client_secret.json`. No primeiro agendamento pela CLI, selecione o canal da marca no navegador. O token será salvo em `automacoes/secrets/youtube_token.json`.

Da raiz do repositório, rode a simulação:

```bash
python3 automacoes/publicar_youtube_api.py --csv media/ready/pacote_semana2_youtube.csv --dry-run
```

Para agendar de fato, instale as dependências e execute o mesmo comando retirando `--dry-run` enquanto os horários ainda estiverem no futuro.

```bash
pip install --user google-api-python-client google-auth-oauthlib
```

Se um lote parar no meio, confira os IDs exibidos e a fila no YouTube Studio. Monte a próxima agenda apenas com os vídeos pendentes. [Guia oficial de autorização do YouTube](https://developers.google.com/youtube/data/guides/authentication)
