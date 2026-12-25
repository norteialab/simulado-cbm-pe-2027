(() => {
  const today = new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Sao_Paulo' });
  const day = Date.parse(today.format(new Date())) / 86400000;
  const moods = {
    focado: ['Focado', 'Resolva cinco questões e anote o motivo de cada erro.', 'simulado'],
    ansioso: ['Ansioso', 'Escolha um único tópico do edital para estudar hoje.', 'edital'],
    cansado: ['Cansado', 'Tá cansado hoje, visse? Descansa sem culpa — amanhã a gente volta arretado.', 'cronograma'],
    desanimado: ['Desanimado', 'Revise só dois cartões. Cada resposta já conta.', 'flashcards']
  };
  const tips = [
    'Antes de responder, procure palavras como “exceto” e “incorreta” no enunciado.',
    'Ao corrigir uma questão, explique por que a alternativa que você marcou estava errada.'
  ];

  const remaining = Date.UTC(2027, 1, 28) / 86400000 - day;
  document.getElementById('sc-countdown').textContent = remaining > 0
    ? (remaining === 1 ? 'Falta 1 dia' : 'Faltam ' + remaining + ' dias') + ' para a prova · 28/02/2027'
    : remaining === 0 ? 'A prova é hoje!' : 'Prova de 28/02/2027 encerrada';
  tips.unshift('Bisu arretado! Na AOCP, confira o mínimo por bloco antes de calcular sua nota geral.');
  document.getElementById('sc-tip').textContent = tips[day % tips.length];
  document.querySelector('#sc-home .sc-moods').innerHTML = Object.entries(moods).map(([key,[label]]) =>
    `<button type="button" data-mood="${key}" aria-pressed="false"><img alt="" src="./img/mascote_${key}.jpg">${label}</button>`).join('');
  const moodKey = 'cbmpe2027_humor_v1';
  montarAlerta('inicioOptin', 'PE');


  function choices(box, prompt, options, select) {
    box.replaceChildren(prompt);
    const row = document.createElement('div');
    row.className = 'sc-options';
    options.forEach((label, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = label;
      button.onclick = () => select(index);
      row.append(button);
    });
    box.append(row);
  }
  function mission(key) {
    const [, task, view] = moods[key];
    document.querySelectorAll('#sc-home [data-mood]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mood === key));
    choices(document.getElementById('sc-mission'), 'Missão do dia · ' + task, ['Abrir missão'], () => goView(view));
  }
  document.querySelectorAll('#sc-home [data-mood]').forEach(b => {
    b.onclick = () => {
      mission(b.dataset.mood);
      try { localStorage.setItem(moodKey, JSON.stringify({ day, key: b.dataset.mood })); } catch { /* Sem armazenamento. */ }
    };
  });
  try {
    const saved = JSON.parse(localStorage.getItem(moodKey));
    if (saved?.day === day && Object.hasOwn(moods, saved.key)) mission(saved.key);
  } catch { /* Ignora registro inválido. */ }

  const quiz = document.getElementById('sc-quiz');
  function challenge() {
    let seconds = 10;
    const timer = document.createElement('strong');
    timer.textContent = '10 s';
    const interval = setInterval(() => {
      timer.textContent = --seconds + ' s';
      if (!seconds) finish(-1);
    }, 1000);
    function finish(index) {
      clearInterval(interval);
      const result = index === 2 ? 'Acertou!' : index < 0 ? 'Tempo esgotado.' : 'Quase!';
      choices(quiz, result + ' A resposta é 24. Para calcular 15% de 160, some 10% (16) e 5% (8).', ['Tentar de novo'], challenge);
      const checkout = 'https://pay.kiwify.com.br/QK5oruR';
      const copy = document.createElement('p');
      copy.textContent = index === 2
        ? 'Mandou bem. No Kit são 6 simulados (360 questões) nesse padrão, com folha de desempenho pra ver onde reprovaria hoje.'
        : 'Essa derruba muita gente. É esse tipo de pegadinha que os 6 simulados (360 questões) treinam.';
      const link = document.createElement('a');
      link.href = checkout;
      link.rel = 'sponsored';
      link.textContent = index === 2 ? `Ver o Kit CBM-PE · R$ 47` : 'Treinar com o Kit CBM-PE · R$ 47';
      quiz.append(copy, link);
    }
    choices(quiz, 'Uma turma tem 160 alunos. Se 15% faltaram, quantos alunos faltaram?', ['16','20','24','32','40'], finish);
    quiz.prepend(timer);
  }
  choices(quiz, '', ['Começar desafio'], challenge);

  const plan = document.getElementById('sc-plan');
  function diagnose() {
    choices(plan, '1/3 · Qual é sua maior dificuldade?', ['Teoria','Questões','TAF'], area => {
      choices(plan, '2/3 · Quanto tempo você tem?', ['10 min','20 min','40 min'], time => {
        choices(plan, '3/3 · Já estudou esse assunto?', ['Sim','Ainda não'], studied => {
          const [task, view] = [
            [['Revise um mapa mental','mapas'], ['Escolha um tópico do edital','edital']],
            [['Refaça questões e corrija os erros','simulado'], ['Pratique com flashcards','flashcards']],
            [['Confira seus índices no simulador','taf'], ['Leia as regras do TAF no edital','edital']]
          ][area][studied];
          choices(plan, `Prioridade do dia · ${task}. Reserve ${[10,20,40][time]} minutos.`,
            ['Começar','Refazer'], action => action ? diagnose() : goView(view));
        });
      });
    });
  }
  diagnose();
})();
