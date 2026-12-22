<template>
  <LayoutHeader>
    <template #left-header>
      <div class="text-lg-medium text-ink-gray-9">{{ __('Reports') }}</div>
    </template>
    <template #right-header>
      <Button
        :label="__('Export CSV')"
        iconLeft="lucide-download"
        :disabled="!report.data"
        @click="exportCsv"
      />
      <Button
        :label="__('Print')"
        iconLeft="lucide-printer"
        :disabled="!report.data"
        @click="printReport"
      />
    </template>
  </LayoutHeader>
  <div class="flex flex-wrap items-end gap-3 border-b px-5 py-3">
    <div class="w-44">
      <FormControl
        v-model="period"
        type="select"
        :label="__('Period')"
        :options="periodOptions"
      />
    </div>
    <template v-if="period === 'custom'">
      <div class="w-40">
        <FormControl v-model="fromDate" type="date" :label="__('From')" />
      </div>
      <div class="w-40">
        <FormControl v-model="toDate" type="date" :label="__('To')" />
      </div>
    </template>
    <div v-if="report.data?.is_manager" class="w-56">
      <FormControl
        v-model="salesperson"
        type="select"
        :label="__('Salesperson')"
        :options="salespersonOptions"
      />
    </div>
    <div v-if="report.data" class="ml-auto text-p-sm text-ink-gray-5">
      {{
        __('{0} to {1} · amounts in {2}', [
          formatDate(report.data.from_date, 'D MMM YYYY'),
          formatDate(report.data.to_date, 'D MMM YYYY'),
          report.data.currency,
        ])
      }}
    </div>
  </div>

  <div v-if="report.loading && !report.data" class="p-10 text-ink-gray-5">
    {{ __('Loading...') }}
  </div>
  <ErrorMessage
    v-else-if="report.error"
    class="p-5"
    :message="report.error.messages?.[0] || report.error.message"
  />
  <div
    v-else-if="report.data"
    ref="reportRef"
    class="flex flex-col gap-8 overflow-y-auto px-5 py-5"
  >
    <!-- headline figures for the selection -->
    <div class="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
      <div
        v-for="tile in tiles"
        :key="tile.label"
        class="rounded-lg border border-outline-gray-2 px-4 py-3"
      >
        <div class="text-p-sm text-ink-gray-5">{{ tile.label }}</div>
        <div class="mt-1 text-2xl-semibold text-ink-gray-9">
          {{ tile.value }}
        </div>
        <div v-if="tile.hint" class="text-p-xs text-ink-gray-5">
          {{ tile.hint }}
        </div>
      </div>
    </div>

    <section v-for="table in tables" :key="table.title">
      <h2 class="mb-1 text-lg-semibold text-ink-gray-9">{{ table.title }}</h2>
      <p class="mb-3 text-p-sm text-ink-gray-5">{{ table.note }}</p>
      <div class="overflow-x-auto rounded-lg border border-outline-gray-2">
        <table class="w-full text-base">
          <thead class="bg-surface-gray-2 text-ink-gray-5">
            <tr>
              <th
                v-for="col in table.columns"
                :key="col.key"
                class="whitespace-nowrap px-3 py-2 font-medium"
                :class="col.numeric ? 'text-right' : 'text-left'"
              >
                {{ col.label }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(row, i) in table.rows"
              :key="i"
              class="border-t border-outline-gray-1"
              :class="row._total ? 'bg-surface-gray-1 font-semibold' : ''"
            >
              <td
                v-for="col in table.columns"
                :key="col.key"
                class="whitespace-nowrap px-3 py-2 text-ink-gray-8"
                :class="col.numeric ? 'text-right tabular-nums' : ''"
              >
                <div
                  v-if="col.bar && !row._total"
                  class="flex items-center justify-end gap-2"
                >
                  <div
                    class="h-2 rounded-sm bg-surface-gray-7"
                    :style="{ width: barWidth(table, col, row) }"
                  />
                  <span>{{ col.format(row[col.key]) }}</span>
                </div>
                <template v-else>{{ col.format(row[col.key]) }}</template>
              </td>
            </tr>
            <tr v-if="!table.rows.length">
              <td
                :colspan="table.columns.length"
                class="px-3 py-4 text-center text-ink-gray-5"
              >
                {{ __('Nothing in this period') }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<script setup>
import LayoutHeader from '@/components/LayoutHeader.vue'
import { getSettings } from '@/stores/settings'
import { formatDate } from '@/utils'
import { createResource, usePageMeta } from 'frappe-ui'
import { computed, ref, watch } from 'vue'

const { brand } = getSettings()

const periodOptions = [
  { label: __('This month'), value: 'this_month' },
  { label: __('Last month'), value: 'last_month' },
  { label: __('This quarter'), value: 'this_quarter' },
  { label: __('This year'), value: 'this_year' },
  { label: __('Last year'), value: 'last_year' },
  { label: __('Custom'), value: 'custom' },
]
const period = ref('this_month')
const fromDate = ref('')
const toDate = ref('')
const salesperson = ref('')

function iso(d) {
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

// [from, to] for the chosen period, as YYYY-MM-DD
const range = computed(() => {
  const now = new Date()
  const y = now.getFullYear()
  const m = now.getMonth()
  switch (period.value) {
    case 'last_month':
      return [iso(new Date(y, m - 1, 1)), iso(new Date(y, m, 0))]
    case 'this_quarter': {
      const q = Math.floor(m / 3) * 3
      return [iso(new Date(y, q, 1)), iso(new Date(y, q + 3, 0))]
    }
    case 'this_year':
      return [iso(new Date(y, 0, 1)), iso(new Date(y, 11, 31))]
    case 'last_year':
      return [iso(new Date(y - 1, 0, 1)), iso(new Date(y - 1, 11, 31))]
    case 'custom':
      return [fromDate.value, toDate.value]
    default:
      return [iso(new Date(y, m, 1)), iso(new Date(y, m + 1, 0))]
  }
})

const report = createResource({
  url: 'isoft_crm.api.reports.get_sales_report',
  makeParams: () => ({
    from_date: range.value[0],
    to_date: range.value[1],
    salesperson: salesperson.value || null,
  }),
  auto: true,
})

watch([range, salesperson], () => {
  if (period.value === 'custom' && (!fromDate.value || !toDate.value)) return
  report.reload()
})

const salespersonOptions = computed(() => [
  { label: __('Everyone'), value: '' },
  ...(report.data?.salespeople || []),
])

// ---------- formatting
const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 })
const money = (v) => (v == null ? '' : number.format(v))
const count = (v) => (v == null ? '' : number.format(v))
const percent = (v) => (v == null ? '–' : `${v}%`)
const days = (v) => (v == null ? '–' : `${v}`)
const text = (v) => v ?? ''

const t = computed(() => report.data?.totals || {})

const tiles = computed(() => [
  {
    label: __('Won'),
    value: money(t.value.won_value),
    hint: __('{0} deals', [count(t.value.won_count)]),
  },
  {
    label: __('Win rate'),
    value: percent(t.value.win_rate),
    hint: __('won ÷ (won + lost)'),
  },
  {
    label: __('Open pipeline'),
    value: money(t.value.pipeline_value),
    hint: __('{0} open deals', [count(t.value.open_deals)]),
  },
  {
    label: __('Weighted pipeline'),
    value: money(t.value.weighted_value),
    hint: __('value × probability'),
  },
  {
    label: __('Visits done'),
    value: count(t.value.visits_done),
    hint: __('{0} planned', [count(t.value.visits_planned)]),
  },
  {
    label: __('Overdue tasks'),
    value: count(t.value.tasks_overdue),
    hint: __('right now'),
  },
])

function withTotal(rows) {
  return [...rows, { ...report.data.totals, _total: true }]
}

const tables = computed(() => {
  const d = report.data
  if (!d) return []
  return [
    {
      title: __('Sales results by salesperson'),
      note: __(
        'Won deals by closing date and lost deals by the date they were marked lost, in the period. Pipeline columns are open deals today.',
      ),
      columns: [
        { key: 'full_name', label: __('Salesperson'), format: text },
        {
          key: 'open_deals',
          label: __('Open deals'),
          numeric: true,
          format: count,
        },
        {
          key: 'pipeline_value',
          label: __('Pipeline'),
          numeric: true,
          format: money,
        },
        {
          key: 'weighted_value',
          label: __('Weighted'),
          numeric: true,
          format: money,
        },
        {
          key: 'forecast_value',
          label: __('Expected to close in period'),
          numeric: true,
          format: money,
        },
        { key: 'won_count', label: __('Won'), numeric: true, format: count },
        {
          key: 'won_value',
          label: __('Won value'),
          numeric: true,
          format: money,
          bar: true,
        },
        { key: 'lost_count', label: __('Lost'), numeric: true, format: count },
        {
          key: 'lost_value',
          label: __('Lost value'),
          numeric: true,
          format: money,
        },
        {
          key: 'win_rate',
          label: __('Win rate'),
          numeric: true,
          format: percent,
        },
        {
          key: 'avg_days_to_close',
          label: __('Avg days to win'),
          numeric: true,
          format: days,
        },
      ],
      rows: withTotal(d.rows),
    },
    {
      title: __('Activity by salesperson'),
      note: __(
        'What each salesperson did in the period. Overdue tasks and open support requests are as of now.',
      ),
      columns: [
        { key: 'full_name', label: __('Salesperson'), format: text },
        {
          key: 'leads_new',
          label: __('New leads'),
          numeric: true,
          format: count,
        },
        {
          key: 'deals_new',
          label: __('New deals'),
          numeric: true,
          format: count,
        },
        {
          key: 'visits_done',
          label: __('Visits done'),
          numeric: true,
          format: count,
          bar: true,
        },
        {
          key: 'visits_planned',
          label: __('Visits planned'),
          numeric: true,
          format: count,
        },
        {
          key: 'calls',
          label: __('Calls logged'),
          numeric: true,
          format: count,
        },
        {
          key: 'quotations',
          label: __('Quotations'),
          numeric: true,
          format: count,
        },
        {
          key: 'quoted_value',
          label: __('Quoted value'),
          numeric: true,
          format: money,
        },
        {
          key: 'tasks_done',
          label: __('Tasks done'),
          numeric: true,
          format: count,
        },
        {
          key: 'tasks_overdue',
          label: __('Overdue tasks'),
          numeric: true,
          format: count,
        },
        {
          key: 'support_open',
          label: __('Support open'),
          numeric: true,
          format: count,
        },
      ],
      rows: withTotal(d.rows),
    },
    {
      title: __('Open pipeline by stage'),
      note: __('Open deals today, in pipeline order.'),
      columns: [
        { key: 'stage', label: __('Stage'), format: text },
        {
          key: 'probability',
          label: __('Probability'),
          numeric: true,
          format: percent,
        },
        { key: 'deals', label: __('Deals'), numeric: true, format: count },
        {
          key: 'value',
          label: __('Value'),
          numeric: true,
          format: money,
          bar: true,
        },
      ],
      rows: d.stages,
    },
    {
      title: __('Lost deals by reason'),
      note: __('Deals marked lost in the period.'),
      columns: [
        { key: 'reason', label: __('Reason'), format: text },
        { key: 'deals', label: __('Deals'), numeric: true, format: count },
        {
          key: 'value',
          label: __('Our value'),
          numeric: true,
          format: money,
          bar: true,
        },
      ],
      rows: d.lost_by_reason,
    },
    {
      title: __('Deals lost to competitors'),
      note: __(
        'Deals marked lost on Competition or Pricing in the period, by the competitor who won them.',
      ),
      columns: [
        { key: 'competitor', label: __('Competitor'), format: text },
        { key: 'deals', label: __('Deals'), numeric: true, format: count },
        {
          key: 'our_value',
          label: __('Our value'),
          numeric: true,
          format: money,
          bar: true,
        },
        {
          key: 'their_avg_price',
          label: __('Their average price'),
          numeric: true,
          format: (v) => (v == null ? '–' : money(v)),
        },
      ],
      rows: d.lost_by_competitor,
    },
  ]
})

function barWidth(table, col, row) {
  const max = Math.max(
    ...table.rows.filter((r) => !r._total).map((r) => Number(r[col.key]) || 0),
  )
  const value = Number(row[col.key]) || 0
  return max ? `${Math.max(2, Math.round((value / max) * 80))}px` : '0px'
}

// ---------- export and print
const reportRef = ref(null)

function exportCsv() {
  const quote = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`
  const lines = []
  for (const table of tables.value) {
    lines.push(quote(table.title))
    lines.push(table.columns.map((c) => quote(c.label)).join(','))
    for (const row of table.rows) {
      lines.push(table.columns.map((c) => quote(row[c.key])).join(','))
    }
    lines.push('')
  }
  const blob = new Blob(['﻿' + lines.join('\n')], {
    type: 'text/csv;charset=utf-8',
  })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `crm-sales-report-${range.value[0]}-${range.value[1]}.csv`
  a.click()
  URL.revokeObjectURL(a.href)
}

function printReport() {
  const d = report.data
  const who = d.salesperson
    ? (salespersonOptions.value.find((o) => o.value === d.salesperson)?.label ??
      d.salesperson)
    : __('All salespeople')
  const win = window.open('', '_blank')
  win.document.write(`<!doctype html><html><head><meta charset="utf-8">
    <title>${__('Sales report')}</title>
    <style>
      body { font: 12px/1.4 system-ui, sans-serif; color: #1f2937; margin: 24px; }
      h1 { font-size: 18px; margin: 0 0 4px; } h2 { font-size: 14px; margin: 20px 0 2px; }
      p { margin: 0 0 8px; color: #6b7280; }
      table { border-collapse: collapse; width: 100%; } th, td { border: 1px solid #e5e7eb; padding: 4px 6px; }
      th { background: #f3f4f6; text-align: left; } .text-right { text-align: right; }
      .grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 8px; }
      .grid > div { border: 1px solid #e5e7eb; border-radius: 6px; padding: 6px 8px; }
      .bg-surface-gray-1 { background: #f9fafb; font-weight: 600; }
      .h-2 { display: none; }
    </style></head><body>
    <h1>${__('Sales report')} · ${who}</h1>
    <p>${d.from_date} – ${d.to_date} · ${d.currency}</p>
    ${reportRef.value.innerHTML}
    </body></html>`)
  win.document.close()
  win.focus()
  win.print()
}

usePageMeta(() => ({ title: __('Reports'), icon: brand.favicon }))
</script>
