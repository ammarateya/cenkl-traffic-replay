export default {
  async fetch(request, env) {
    if (new URL(request.url).pathname !== '/submit') return env.ASSETS.fetch(request);
    const reply = (text, status) => new Response(text, {status});
    if (request.method !== 'POST') return reply('Use POST.', 405);
    let form;
    try { form = await request.json(); } catch { return reply('Invalid form.', 400); }
    if (!env.SUBMISSION_CODE || form?.code !== env.SUBMISSION_CODE) return reply('Invalid submission code.', 403);
    if (!/^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/?$/.test(form.repo) || !/^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/.test(form.email) || typeof form.notes !== 'string' || form.notes.length > 2000) return reply('Check the repository, email and configuration fields.', 400);
    const id = crypto.randomUUID();
    const dispatch = await fetch('https://api.github.com/repos/'+env.TESTBED_REPO+'/actions/workflows/proxy-smoke.yml/dispatches',{
      method:'POST',headers:{Authorization:'Bearer '+env.GITHUB_TOKEN,'User-Agent':'cenkl-submissions','Content-Type':'application/json'},
      body:JSON.stringify({ref:'main',inputs:{repo:form.repo,notes:form.notes,id}})
    });
    if (!dispatch.ok) return reply('The test queue could not accept this submission.', 502);
    const email = await fetch('https://api.resend.com/emails',{method:'POST',headers:{Authorization:'Bearer '+env.RESEND_API_KEY,'Content-Type':'application/json'},body:JSON.stringify({from:env.RECEIPT_FROM,to:[form.email],subject:'CenKL test queued',text:'We queued your proxy smoke test. Submission ID '+id+'. Repository '+form.repo+'.'})}).catch(()=>null);
    return reply('Test queued. Submission '+id+'. '+(email?.ok?'Receipt sent.':'Email delivery could not be confirmed.'),202);
  }
};
