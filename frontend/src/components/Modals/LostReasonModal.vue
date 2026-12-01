<template>
  <Dialog v-model:open="show" :title="__('Lost Reason')" @close="cancel">
    <template #default>
      <div class="-mt-3 mb-4 text-p-base text-ink-gray-7">
        {{
          __('Please provide a reason for marking this {0} as lost', [
            doctype.toLowerCase().replace('crm ', ''),
          ])
        }}
      </div>
      <div class="flex flex-col gap-3">
        <div>
          <div class="mb-2 text-sm text-ink-gray-5">
            {{ __('Lost Reason') }}
            <span class="text-ink-red-4">*</span>
          </div>
          <Link
            ref="linkRef"
            class="form-control flex-1 truncate"
            :value="lostReason"
            doctype="CRM Lost Reason"
            :onCreate="onCreate"
            @change="(v) => (lostReason = v)"
          />
        </div>
        <template v-if="askCompetitor">
          <div>
            <div class="mb-2 text-sm text-ink-gray-5">
              {{ __('Lost To') }}
              <span class="text-ink-red-4">*</span>
            </div>
            <Link
              ref="competitorRef"
              class="form-control flex-1 truncate"
              :value="competitor"
              doctype="CRM Competitor"
              :placeholder="__('Competitor')"
              :onCreate="onCreateCompetitor"
              @change="(v) => (competitor = v)"
            />
          </div>
          <div>
            <div class="mb-2 text-sm text-ink-gray-5">
              {{ __('Their Winning Price') }}
              <span v-if="lostReason == 'Pricing'" class="text-ink-red-4"
                >*</span
              >
            </div>
            <FormControl
              class="form-control flex-1"
              type="number"
              :value="competitorPrice"
              @change="(e) => (competitorPrice = e.target.value)"
            />
          </div>
        </template>
        <div>
          <div class="mb-2 text-sm text-ink-gray-5">
            {{ __('Lost Notes') }}
            <span v-if="lostReason == 'Other'" class="text-ink-red-4">*</span>
          </div>
          <FormControl
            class="form-control flex-1 truncate"
            type="textarea"
            :value="lostNotes"
            @change="(e) => (lostNotes = e.target.value)"
          />
        </div>
      </div>
    </template>
    <template #actions>
      <div class="flex justify-between items-center gap-2">
        <div><ErrorMessage :message="error" /></div>
        <div class="flex gap-2">
          <Button :label="__('Cancel')" @click="cancel" />
          <Button variant="solid" :label="__('Save')" @click="save" />
        </div>
      </div>
    </template>
  </Dialog>
</template>
<script setup>
import Link from '@/components/Controls/Link.vue'
import { createDocument } from '@/composables/document'
import { Dialog } from 'frappe-ui'
import { computed, ref } from 'vue'

const props = defineProps({
  doctype: { type: String, default: 'CRM Lead' },
  document: { type: Object, default: null },
})

const emit = defineEmits(['save', 'cancel'])

const show = defineModel({ type: Boolean })

const linkRef = ref(null)
const doc = props.document?.doc
const lostReason = ref(doc?.lost_reason || '')
const lostNotes = ref(doc?.lost_notes || '')
const error = ref('')

// a deal lost on competition or price records who won it, and at what price
const competitorRef = ref(null)
const competitor = ref(doc?.lost_to_competitor || '')
const competitorPrice = ref(doc?.competitor_price || '')
const askCompetitor = computed(
  () =>
    props.doctype === 'CRM Deal' &&
    ['Competition', 'Pricing'].includes(lostReason.value),
)

function cancel() {
  show.value = false
  error.value = ''
  lostReason.value = ''
  lostNotes.value = ''
  if (doc) {
    doc.status = props.document.originalDoc.status
  }
  emit('cancel')
}

function save() {
  if (!lostReason.value) {
    error.value = __('Lost Reason is required')
    return
  }
  if (lostReason.value === 'Other' && !lostNotes.value) {
    error.value = __('Lost Notes are required when Lost Reason is "Other"')
    return
  }
  if (askCompetitor.value && !competitor.value) {
    error.value = __('Choose the competitor the deal was lost to')
    return
  }
  if (
    askCompetitor.value &&
    lostReason.value === 'Pricing' &&
    !Number(competitorPrice.value)
  ) {
    error.value = __("Enter the competitor's winning price")
    return
  }

  error.value = ''
  show.value = false

  const values = { lost_reason: lostReason.value, lost_notes: lostNotes.value }
  if (props.doctype === 'CRM Deal') {
    values.lost_to_competitor = askCompetitor.value ? competitor.value : null
    values.competitor_price = askCompetitor.value
      ? Number(competitorPrice.value) || 0
      : 0
  }

  if (doc) {
    Object.assign(doc, values)
    props.document.save.submit()
  }
  emit('save', values)
  lostReason.value = ''
  lostNotes.value = ''
}

function onCreateCompetitor(value, close) {
  createDocument('CRM Competitor', { competitor_name: value }, close, (d) => {
    competitor.value = d.name
    competitorRef.value?.reload('', true)
  })
}

function onCreate(value, close) {
  let doc = { lost_reason: value }
  createDocument('CRM Lost Reason', doc, close, (doc) => {
    lostReason.value = doc.name
    linkRef.value?.reload('', true)
  })
}
</script>
