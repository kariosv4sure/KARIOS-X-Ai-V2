document.getElementById('ask-form')?.addEventListener('submit', async function(e) {
  e.preventDefault();
  const question = this.question.value.trim();
  const resultDiv = document.getElementById('result');
  resultDiv.innerHTML = '🧠 Thinking...';

  try {
    const res = await fetch('/ask', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ question })
    });
    const data = await res.json();
    const ans = data.response || data.answer;
    const formatted = ans?.replace(/\n/g, '<br>') || '⚠️ No answer.';
    resultDiv.innerHTML = `<h3>Answer:</h3><p>${formatted}</p>`;
  } catch (err) {
    resultDiv.innerHTML = `❌ Error contacting AI.`;
  }
});
