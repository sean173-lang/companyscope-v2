import { useEffect, useRef, useState, type FormEvent } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import {
  ArrowUpRight,
  ChevronDown,
  LoaderCircle,
  MessageSquareText,
  RotateCcw,
  Send,
  Sparkles,
} from 'lucide-react'
import {
  askCompanyScope,
  type AskAnswer,
  type AskConversationTurn,
  type AskProgress,
  type AskReference,
} from '../lib/company'

const suggestions = [
  'What are the most important due diligence considerations?',
  'Who appears to control this company in the available records?',
  'What has changed since the previous research?',
  'Are there contradictions or important information gaps?',
]

type Exchange = { id: number; question: string; answer: AskAnswer | null }

type MutableBusyState = { current: boolean }
type SubmissionFlow = {
  question: string
  conversation: AskConversationTurn[]
  busy: MutableBusyState
  onStart: (question: string) => void
  request: (
    question: string,
    conversation: AskConversationTurn[],
    onProgress: (progress: AskProgress) => void,
  ) => Promise<AskAnswer>
  onProgress: (progress: AskProgress) => void
  onSuccess: (question: string, answer: AskAnswer) => void
  onError: (error: unknown, question: string) => void
  onFinish: () => void
}

export async function executeAskSubmission(flow: SubmissionFlow): Promise<void> {
  const question = flow.question.trim()
  if (!question || flow.busy.current) return
  flow.busy.current = true
  flow.onStart(question)
  try {
    const answer = await flow.request(question, flow.conversation, flow.onProgress)
    flow.onSuccess(question, answer)
  } catch (error) {
    flow.onError(error, question)
  } finally {
    flow.busy.current = false
    flow.onFinish()
  }
}

export function createQuestionClickHandler(
  question: string,
  submitQuestion: (value: string) => Promise<void>,
) {
  return () => submitQuestion(question)
}

export function QuestionSuggestion({
  question,
  disabled,
  onSubmit,
}: {
  question: string
  disabled: boolean
  onSubmit: (value: string) => Promise<void>
}) {
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={createQuestionClickHandler(question, onSubmit)}
    >
      {question}<ArrowUpRight size={11} />
    </button>
  )
}

export function scrollTranscriptToLatest(
  transcript: { scrollTop: number; scrollHeight: number } | null,
) {
  if (transcript) transcript.scrollTop = transcript.scrollHeight
}

function RecordDetails({ reference }: { reference: AskReference }) {
  const eventDate = reference.event_date ? `Event ${reference.event_date}` : ''
  const captureDate = reference.captured_at
    ? ` · Captured ${reference.captured_at.slice(0, 10)}`
    : reference.date
      ? ` · ${reference.date}`
      : ''
  const version = reference.snapshot_version ? ` · Snapshot v${reference.snapshot_version}` : ''

  return (
    <span className="cs-ask-citation-detail">
      <details>
        <summary aria-label={`Open evidence ${reference.id}`}>
          [{reference.id.startsWith('snapshot:') ? 'Registry' : reference.kind.replaceAll('_', ' ')}]
        </summary>
        <span className="cs-ask-citation-card">
          <strong>{reference.title}</strong>
          <small>{eventDate}{captureDate}{version}{reference.historical ? ' · historical record' : ''}</small>
          {reference.excerpt && <span>{reference.excerpt}</span>}
          {reference.url && (
            <a href={reference.url} target="_blank" rel="noreferrer">
              Open source <ArrowUpRight size={11} />
            </a>
          )}
        </span>
      </details>
    </span>
  )
}

export function StructuredAnswer({ answer }: { answer: AskAnswer }) {
  const summaryReferences = (answer.summary_reference_ids ?? [])
    .map((id) => answer.references.find(
      (item) => item.id === id || item.related_source_ids.includes(id),
    ))
    .filter((item): item is AskReference => Boolean(item))

  return (
    <>
      <p>{answer.answer}</p>
      {summaryReferences.length > 0 && (
        <span className="cs-ask-inline-citations">
          {summaryReferences.slice(0, 3).map((reference) => (
            <RecordDetails key={`summary-${reference.id}`} reference={reference} />
          ))}
        </span>
      )}
      {answer.sections?.length > 0 && (
        <div className="cs-ask-structured">
          {answer.sections.map((section, sectionIndex) => (
            <section key={`${sectionIndex}-${section.heading}`}>
              <h4>{section.heading}</h4>
              <ul>
                {section.points.map((point, pointIndex) => (
                  <li key={`${pointIndex}-${point.text}`} className={`is-${point.kind}`}>
                    <span>{point.text}</span>
                    {point.event_date && (
                      <small className="cs-ask-event-dates">
                        Event {point.event_date}
                        {point.captured_at ? ` · Captured ${point.captured_at.slice(0, 10)}` : ''}
                      </small>
                    )}
                    {point.reference_ids.length > 0 && (
                      <span className="cs-ask-inline-citations">
                        {point.reference_ids.map((id) => {
                          const reference = answer.references.find(
                            (item) => item.id === id || item.related_source_ids.includes(id),
                          )
                          return reference ? <RecordDetails key={id} reference={reference} /> : null
                        })}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      )}
    </>
  )
}

export function AskCompanyScope({
  companyId,
  companyName,
  token,
  workspaceId,
}: {
  companyId: string
  companyName: string
  token?: string
  workspaceId?: string
}) {
  const [question, setQuestion] = useState('')
  const [exchanges, setExchanges] = useState<Exchange[]>([])
  const [conversation, setConversation] = useState<AskConversationTurn[]>([])
  const [progress, setProgress] = useState<AskProgress | null>(null)
  const [error, setError] = useState('')
  const reducedMotion = useReducedMotion()
  const transcriptRef = useRef<HTMLDivElement>(null)
  const inFlightRef = useRef(false)
  const nextExchangeId = useRef(0)

  useEffect(() => {
    scrollTranscriptToLatest(transcriptRef.current)
  }, [exchanges, progress, error])

  const submitQuestion = async (value: string) => {
    const normalized = value.trim()
    if (!normalized || !token || !workspaceId || inFlightRef.current) return

    const exchangeId = nextExchangeId.current++
    const priorConversation = conversation
    await executeAskSubmission({
      question: normalized,
      conversation: priorConversation,
      busy: inFlightRef,
      onStart: (selectedQuestion) => {
        setQuestion('')
        setError('')
        setProgress({ stage: 'retrieval', state: 'running' })
        setExchanges((current) => [
          ...current,
          { id: exchangeId, question: selectedQuestion, answer: null },
        ])
        setConversation((current) => {
          const next: AskConversationTurn[] = [
            ...current,
            { role: 'user', content: selectedQuestion },
          ]
          return next.slice(-8)
        })
      },
      request: (selectedQuestion, previousConversation, onProgress) => askCompanyScope(
        token,
        workspaceId,
        companyId,
        selectedQuestion,
        previousConversation,
        onProgress,
      ),
      onProgress: (state) => {
        if (state.state === 'running') setProgress(state)
      },
      onSuccess: (_selectedQuestion, answer) => {
        setExchanges((current) => current.map((exchange) => (
          exchange.id === exchangeId ? { ...exchange, answer } : exchange
        )))
        setConversation((current) => {
          const next: AskConversationTurn[] = [
            ...current,
            { role: 'assistant', content: answer.answer },
          ]
          return next.slice(-8)
        })
      },
      onError: (requestError, selectedQuestion) => {
        setError(
          requestError instanceof Error
            ? requestError.message
            : 'Ask CompanyScope could not complete this answer.',
        )
        setConversation((current) => {
          const lastTurn = current.at(-1)
          return lastTurn?.role === 'user' && lastTurn.content === selectedQuestion
            ? current.slice(0, -1)
            : current
        })
      },
      onFinish: () => setProgress(null),
    })
  }

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    void submitQuestion(question)
  }

  const reset = () => {
    if (inFlightRef.current) return
    setExchanges([])
    setConversation([])
    setQuestion('')
    setError('')
  }

  return (
    <section className="cs-ask-view" aria-labelledby="ask-companyscope-heading">
      <header className="cs-profile-section-heading cs-ask-heading">
        <div>
          <span className="cs-kicker">SAVED CORPORATE KNOWLEDGE</span>
          <h3 id="ask-companyscope-heading">Ask CompanyScope</h3>
          <p>Answers use saved company records only. No registry or web research is started.</p>
        </div>
        <button
          type="button"
          className="cs-quiet-button"
          onClick={reset}
          disabled={Boolean(progress) || (!exchanges.length && !conversation.length)}
        >
          <RotateCcw size={13} /> Reset conversation
        </button>
      </header>
      <div className="cs-ask-transcript" aria-live="polite" ref={transcriptRef}>
        {!exchanges.length && (
          <div className="cs-ask-welcome">
            <span className="cs-ask-emblem"><MessageSquareText size={18} /></span>
            <div>
              <strong>Explore {companyName}'s saved intelligence</strong>
              <p>Ask about ownership, governance, filings, registered security, historical changes or evidence gaps.</p>
            </div>
          </div>
        )}
        {exchanges.map(({ id, question: asked, answer }) => (
          <motion.article layout className="cs-ask-exchange" key={id} initial={reducedMotion ? false : { opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: reducedMotion ? 0 : .22, ease: [.22, 1, .36, 1] }}>
            <div className="cs-ask-question"><span>You</span><p>{asked}</p></div>
            {answer ? (
              <motion.div className="cs-ask-answer" initial={reducedMotion ? false : { opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: reducedMotion ? 0 : .2 }}>
                <span>
                  <Sparkles size={12} /> CompanyScope · {
                    answer.analysis_status === 'completed'
                      ? 'AI interpretation'
                      : answer.analysis_status === 'knowledge_unavailable'
                        ? 'Knowledge unavailable'
                        : answer.analysis_status === 'unverified'
                          ? 'No source-linked answer'
                          : 'Analysis unavailable'
                  }
                </span>
                <StructuredAnswer answer={answer} />
                {answer.references.length > 0 && (
                  <details className="cs-ask-references">
                    <summary><ChevronDown size={12} /> Supporting records <span>{answer.references.length}</span></summary>
                    <ol>
                      {answer.references.map((reference) => (
                        <li key={reference.id}>
                          <div>
                            <strong>{reference.title}</strong>
                            <small>
                              {reference.kind.replaceAll('_', ' ')}
                              {reference.snapshot_version ? ` · Snapshot v${reference.snapshot_version}` : ''}
                              {reference.event_date ? ` · Event ${reference.event_date}` : ''}
                              {reference.captured_at ? ` · Captured ${reference.captured_at.slice(0, 10)}` : ''}
                              {reference.historical ? ' · historical' : ' · latest captured'}
                            </small>
                            {reference.excerpt && <p>{reference.excerpt}</p>}
                            {reference.url && (
                              <a href={reference.url} target="_blank" rel="noreferrer">
                                Open official or cited source <ArrowUpRight size={11} />
                              </a>
                            )}
                            {reference.related_source_ids.length > 0 && (
                              <details className="cs-ask-source-ids">
                                <summary>
                                  Also captured in {reference.related_source_ids.length} duplicate source record
                                  {reference.related_source_ids.length === 1 ? '' : 's'}
                                </summary>
                                <code>{reference.id}{reference.related_source_ids.map((sourceId) => ` · ${sourceId}`).join('')}</code>
                              </details>
                            )}
                          </div>
                        </li>
                      ))}
                    </ol>
                  </details>
                )}
                {answer.limitations.length > 0 && (
                  <details className="cs-ask-limitations">
                    <summary>Limitations and unavailable information</summary>
                    <ul>{answer.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}</ul>
                  </details>
                )}
                {answer.usage && (
                  <small className="cs-ask-usage">
                    Analysis usage · {answer.usage.input_tokens ?? '—'} input / {answer.usage.output_tokens ?? '—'} output tokens
                  </small>
                )}
                {answer.follow_up_questions.length > 0 && (
                  <div className="cs-ask-followups">
                    <small>Suggested follow-up</small>
                    {answer.follow_up_questions.map((followup) => (
                      <QuestionSuggestion
                        key={followup}
                        question={followup}
                        disabled={Boolean(progress)}
                        onSubmit={submitQuestion}
                      />
                    ))}
                  </div>
                )}
              </motion.div>
            ) : (
            null
            )}
          </motion.article>
        ))}
        <AnimatePresence initial={false}>{progress && (
          <motion.div className="cs-ask-progress" role="status" initial={reducedMotion ? false : { opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }} exit={reducedMotion ? undefined : { opacity: 0, y: -3 }} transition={{ duration: reducedMotion ? 0 : .18 }}>
            <LoaderCircle size={14} className="spin" />
            {progress.stage === 'retrieval' ? 'Retrieving saved company records…' : 'Preparing a grounded answer…'}
          </motion.div>
        )}</AnimatePresence>
        {error && <div className="cs-inline-error" role="alert">{error}</div>}
      </div>
      {!token || !workspaceId ? (
        <p className="cs-empty-note">An authenticated workspace session is required to ask about saved company records.</p>
      ) : (
        <form className="cs-ask-composer" onSubmit={handleSubmit}>
          <label className="cs-sr-only" htmlFor="ask-companyscope-question">Ask a question about {companyName}</label>
          <textarea
            id="ask-companyscope-question"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask about this company's saved records…"
            maxLength={1200}
            rows={2}
            disabled={Boolean(progress)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault()
                void submitQuestion(question)
              }
            }}
          />
          <button type="submit" aria-label="Send question" disabled={Boolean(progress) || question.trim().length < 2}>
            <Send size={15} /> Ask
          </button>
          <small>Saved records only · Enter to send · Shift + Enter for a new line</small>
        </form>
      )}
      {!exchanges.length && (
        <div className="cs-ask-suggestions">
          <span>Try asking</span>
          {suggestions.map((suggestion) => (
            <QuestionSuggestion
              key={suggestion}
              question={suggestion}
              onSubmit={submitQuestion}
              disabled={!token || !workspaceId || Boolean(progress)}
            />
          ))}
        </div>
      )}
      <p className="cs-ask-disclaimer">AI interpretation · Human review required. Record references establish provenance, not semantic verification or legal advice.</p>
    </section>
  )
}
