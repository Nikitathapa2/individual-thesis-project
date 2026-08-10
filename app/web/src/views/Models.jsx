import { useEffect, useState } from 'react'
import { Loader2, Trophy } from 'lucide-react'
import { getModels } from '../api'
import DataTable from '../components/DataTable'
import { useRegisterExport } from '../lib/export'

export default function Models() {
  const [m, setM] = useState(null)
  useEffect(() => { getModels().then(setM).catch(() => setM({})) }, [])

  const summary = m?.summary || []
  useRegisterExport('model-summary', summary)

  return (
    <>
      <header className="page-head">
        <h1 className="page-title">Models</h1>
        <p className="page-sub">
          The fine-tuned transformer is compared against a simple baseline — this tests
          Hypothesis H1 (ML beats keyword / baseline approaches).
        </p>
      </header>

      {!m ? <div className="center"><Loader2 className="spin" /> Loading models…</div> : (
        <>
          <div className="card">
            <h3 className="card-title"><Trophy size={16} /> Result summary — test set (2,000 labels)</h3>
            <DataTable
              data={summary}
              pageSize={0}
              empty="No results loaded."
              initial={{ key: 'f1', dir: 'desc' }}
              maxHeight={320}
              columns={[
                { key: 'name', header: 'Model', sortable: true },
                { key: 'f1', header: 'Test F1 (Protest)', sortable: true, align: 'right', cellClass: 'tnum' },
                { key: 'recall', header: 'Recall', sortable: true, align: 'right', cellClass: 'tnum' },
                { key: 'accuracy', header: 'Accuracy', sortable: true, align: 'right', cellClass: 'tnum' },
              ]}
            />
          </div>

          <div className="card">
            <h3 className="card-title">Baseline — full report</h3>
            <pre className="metrics">{m.baseline}</pre>
          </div>
          <div className="card">
            <h3 className="card-title">MuRIL — full report</h3>
            <pre className="metrics">{m.muril}</pre>
          </div>
          <div className="card">
            <h3 className="card-title">XLM-R — full report</h3>
            <pre className="metrics">{m.xlmr}</pre>
          </div>
        </>
      )}
    </>
  )
}
