import {
  Hospital,
  ReceiptText,
  ClipboardCheck,
  Files,
  MessagesSquare,
  Send,
  Stethoscope,
  Wallet,
  ArrowRight,
} from 'lucide-react'

// These are typical handoffs, never live claim status.
const journeys = {
  cashless: [
    [
      Hospital,
      'Hospital insurance desk',
      'Ask whether the hospital accepts your plan and has sent the request.',
    ],
    [
      ClipboardCheck,
      'Insurer review',
      'Keep the request number. Initial approval can change when the final bill arrives.',
    ],
    [ReceiptText, 'At discharge', 'Ask for the final decision and a list of charges you need to pay.'],
  ],
  reimbursement: [
    [
      Files,
      'Collect your records',
      'Keep the itemised bill, receipts and discharge summary if you stayed in hospital.',
    ],
    [
      Send,
      'Send to the insurer',
      'Confirm the deadline and where to file. Save copies and your claim reference.',
    ],
    [
      ReceiptText,
      'Check the decision',
      'Compare the settlement statement with your bill. Ask about each deduction.',
    ],
  ],
  outpatient: [
    [Stethoscope, 'Check the visit', 'Ask whether your plan includes clinic visits and this provider.'],
    [
      Files,
      'Save the paperwork',
      'Keep the prescription, consultation bill and receipts for medicines or tests.',
    ],
    [Wallet, 'Confirm your share', 'Ask about visit limits and any part of the bill you must pay.'],
  ],
  alternative: [
    [MessagesSquare, 'Get an explanation', 'Ask for the hospital or insurer’s response in writing.'],
    [Files, 'Keep your records', 'Save the itemised bill, receipts and any decision letter.'],
    [
      ClipboardCheck,
      'Check the next option',
      'Ask whether you can file for reimbursement and when it is due.',
    ],
  ],
  clarify: [
    [
      Hospital,
      'In hospital or planning a stay',
      'Ask the hospital desk about cashless care. The insurer pays the approved amount directly.',
    ],
    [
      ReceiptText,
      'Already paid the bill',
      'Ask the insurer how to claim back eligible costs. Keep your receipts.',
    ],
    [
      Stethoscope,
      'Clinic visit only',
      'Ask your benefits team whether your plan includes outpatient expenses.',
    ],
  ],
} as const

export function ClaimSteps({ kind }: { kind: string }) {
  const steps = journeys[kind as keyof typeof journeys] ?? journeys.clarify
  return (
    <ol
      className="gp-journey"
      aria-label={kind === 'clarify' ? 'Which situation fits?' : 'Typical claim steps'}
    >
      {steps.map(([Icon, title, detail], index) => (
        <li key={title}>
          <div className="gp-stage">
            <span>
              <Icon size={19} aria-hidden="true" />
            </span>
            <b>{title}</b>
          </div>
          <p>{detail}</p>
          {kind !== 'clarify' && index < steps.length - 1 && (
            <ArrowRight aria-hidden="true" className="gp-next" size={17} />
          )}
        </li>
      ))}
    </ol>
  )
}
