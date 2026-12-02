import assert from 'node:assert/strict'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import test from 'node:test'
import { createServer } from 'vite'

const vite = await createServer({
  configFile: 'vite.config.ts',
  appType: 'custom',
  server: { middlewareMode: true, ws: false },
})
const {
  AskCompanyScope,
  QuestionSuggestion,
  StructuredAnswer,
  executeAskSubmission,
  scrollTranscriptToLatest,
} = await vite.ssrLoadModule('/src/components/AskCompanyScope.tsx')
const { askCompanyScope } = await vite.ssrLoadModule('/src/lib/company.ts')

test.after(async () => vite.close())

test('Ask CompanyScope presents suggested questions, reset, and evidence transparency', () => {
  const markup = renderToStaticMarkup(React.createElement(AskCompanyScope, {
    companyId: 'company-1', companyName: 'Synthetic Example Limited', token: 'test-token', workspaceId: 'workspace-1',
  }))
  for (const text of [
    'Ask CompanyScope',
    'What are the most important due diligence considerations?',
    'Who appears to control this company in the available records?',
    'Reset conversation',
    'Saved records only',
    'Record references establish provenance',
  ]) assert.ok(markup.includes(text), `Expected Ask CompanyScope UI to include ${text}`)
  assert.ok(markup.includes('textarea'))
})

test('structured answer renders headings, dated findings, safe text, and inline evidence details', () => {
  const markup = renderToStaticMarkup(React.createElement(StructuredAnswer, {
    answer: {
      answer: 'A filing was captured recently.',
      summary_reference_ids: ['event:e1'],
      sections: [{ heading: 'Recent developments', points: [{
        text: '<script>untrusted claim</script>', kind: 'observation', reference_ids: ['event:e1'],
        event_date: '2026-10-17', captured_at: '2026-11-29T10:00:00Z',
      }] }],
      references: [{ id: 'event:e1', kind: 'corporate_event', title: 'Accounts filing', date: '2026-10-17', event_date: '2026-10-17', captured_at: '2026-11-29T10:00:00Z', snapshot_version: 4, url: null, excerpt: 'Filing captured in snapshot.', historical: false, related_source_ids: [] }],
    },
  }))
  assert.ok(markup.includes('<h4>Recent developments</h4>'))
  assert.ok(markup.includes('Event 2026-10-17'))
  assert.ok(markup.includes('Captured 2026-11-29'))
  assert.ok(markup.includes('Open evidence event:e1'))
  assert.ok(markup.includes('&lt;script&gt;untrusted claim&lt;/script&gt;'))
  assert.ok(!markup.includes('<script>untrusted claim</script>'))
})

test('initial and follow-up suggestion click handlers submit with conversation, loading, and duplicate guards', async () => {
  const history = []
  const progress = []
  const asked = []
  const busy = { current: false }
  let releaseAnswer
  const deferred = new Promise((resolve) => { releaseAnswer = resolve })
  let requestCount = 0
  const submit = (question) => executeAskSubmission({
    question,
    conversation: history.slice(),
    busy,
    onStart: (selected) => { asked.push(selected); history.push({ role: 'user', content: selected }) },
    request: async (selected, conversation, onProgress) => {
      requestCount += 1
      progress.push({ stage: 'retrieval', state: 'running' })
      onProgress({ stage: 'retrieval', state: 'completed' })
      onProgress({ stage: 'analysis', state: 'running' })
      if (requestCount === 1) assert.deepEqual(conversation, [])
      else assert.equal(conversation.at(-1)?.role, 'assistant')
      return deferred.then(() => ({ answer: `Answered: ${selected}` }))
    },
    onProgress: (state) => progress.push(state),
    onSuccess: (_selected, answer) => history.push({ role: 'assistant', content: answer.answer }),
    onError: (error) => { throw error },
    onFinish: () => progress.push({ stage: 'analysis', state: 'completed' }),
  })

  const initialButton = QuestionSuggestion({
    question: 'What should I investigate before an acquisition?', disabled: false, onSubmit: submit,
  })
  assert.equal(initialButton.type, 'button')
  const firstClick = initialButton.props.onClick()
  const duplicateClick = initialButton.props.onClick()
  assert.equal(requestCount, 1)
  assert.equal(asked[0], 'What should I investigate before an acquisition?')
  assert.equal(busy.current, true)
  assert.ok(progress.some((state) => state.stage === 'retrieval' && state.state === 'running'))
  assert.ok(progress.some((state) => state.stage === 'analysis' && state.state === 'running'))
  releaseAnswer()
  await Promise.all([firstClick, duplicateClick])
  assert.equal(busy.current, false)
  assert.deepEqual(history.map((turn) => turn.role), ['user', 'assistant'])

  const followUpButton = QuestionSuggestion({
    question: 'What about the registered charges?', disabled: false, onSubmit: submit,
  })
  await followUpButton.props.onClick()
  assert.equal(requestCount, 2)
  assert.equal(asked[1], 'What about the registered charges?')
  assert.equal(history[1].content, 'Answered: What should I investigate before an acquisition?')
  assert.equal(history.at(-1).content, 'Answered: What about the registered charges?')

  const transcript = { scrollTop: 0, scrollHeight: 640 }
  scrollTranscriptToLatest(transcript)
  assert.equal(transcript.scrollTop, 640)
})

test('suggested question errors clear loading and use the same visible error callback', async () => {
  const busy = { current: false }
  const states = []
  const failureButton = QuestionSuggestion({
    question: 'Who appears to control this company?',
    disabled: false,
    onSubmit: (question) => executeAskSubmission({
      question,
      conversation: [],
      busy,
      onStart: () => states.push('started'),
      request: async () => { throw new Error('Mocked answer failure') },
      onProgress: () => {},
      onSuccess: () => {},
      onError: (error) => states.push(error.message),
      onFinish: () => states.push('finished'),
    }),
  })
  await failureButton.props.onClick()
  assert.deepEqual(states, ['started', 'Mocked answer failure', 'finished'])
  assert.equal(busy.current, false)
})

test('Ask request streams real retrieval and analysis progress with selected-company conversation context', async () => {
  const originalFetch = globalThis.fetch
  let capturedRequest
  const answer = {
    company_id: 'company-1',
    answer: 'The saved snapshot records this observation.',
    sections: [],
    summary_reference_ids: ['snapshot:s1'],
    question_intent: 'changes_since_previous',
    context_characters: 800,
    follow_up_questions: ['Which prior filing?'],
    references: [{ id: 'snapshot:s1', kind: 'snapshot', title: 'Snapshot v2', date: null, event_date: null, captured_at: null, snapshot_version: 2, url: null, excerpt: null, historical: false, related_source_ids: [] }],
    retrieval_count: 2,
    analysis_status: 'completed',
    usage: { input_tokens: 400, output_tokens: 60 },
    limitations: [],
  }
  const events = [
    'event: progress\ndata: {"stage":"retrieval","state":"running"}\n\n',
    'event: progress\ndata: {"stage":"retrieval","state":"completed","record_count":2}\n\n',
    'event: progress\ndata: {"stage":"analysis","state":"running"}\n\n',
    `event: result\ndata: ${JSON.stringify(answer)}\n\n`,
  ].join('')
  globalThis.fetch = async (url, options) => {
    capturedRequest = { url: String(url), options }
    return new Response(new ReadableStream({
      start(controller) {
        controller.enqueue(new TextEncoder().encode(events))
        controller.close()
      },
    }), { status: 200, headers: { 'Content-Type': 'text/event-stream' } })
  }
  try {
    const progress = []
    const result = await askCompanyScope(
      'test-token', 'workspace-1', 'company-1', 'What changed?',
      [{ role: 'user', content: 'Earlier question' }, { role: 'assistant', content: 'Prior answer' }],
      (stage) => progress.push(stage),
    )
    assert.equal(capturedRequest.url.endsWith('/companies/company-1/ask/stream'), true)
    assert.equal(capturedRequest.options.method, 'POST')
    assert.equal(capturedRequest.options.headers['X-Workspace-ID'], 'workspace-1')
    assert.deepEqual(JSON.parse(capturedRequest.options.body).conversation, [
      { role: 'user', content: 'Earlier question' }, { role: 'assistant', content: 'Prior answer' },
    ])
    assert.equal(result.answer, answer.answer)
    assert.equal(result.references[0].id, 'snapshot:s1')
    assert.deepEqual(progress.map((item) => `${item.stage}:${item.state}`), [
      'retrieval:running', 'retrieval:completed', 'analysis:running',
    ])
  } finally {
    globalThis.fetch = originalFetch
  }
})
