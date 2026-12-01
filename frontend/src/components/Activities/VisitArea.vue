<template>
  <div
    class="flex cursor-pointer gap-6 rounded-4 p-2.5 duration-300 ease-in-out hover:bg-surface-gray-1"
    @click="modalRef.showVisit(visit)"
  >
    <div class="flex flex-1 flex-col gap-1.5 truncate text-base">
      <div class="flex items-center gap-2">
        <span class="truncate font-medium text-ink-gray-9">
          {{ visit.subject }}
        </span>
        <Badge
          :label="__(visit.status)"
          :theme="statusTheme[visit.status] || 'gray'"
          variant="subtle"
          size="sm"
        />
      </div>
      <div class="flex flex-wrap items-center gap-1.5 text-ink-gray-8">
        <span>{{ __(visit.visit_type) }}</span>
        <DotIcon class="h-2.5 w-2.5 text-ink-gray-5" :radius="2" />
        <Tooltip :text="formatDate(visit.start, 'ddd, MMM D, YYYY | hh:mm a')">
          <div class="flex items-center gap-1.5">
            <CalendarIcon />
            <span>{{ formatDate(visit.start, 'D MMM, hh:mm a') }}</span>
          </div>
        </Tooltip>
        <template v-if="visit.duration">
          <DotIcon class="h-2.5 w-2.5 text-ink-gray-5" :radius="2" />
          <span>{{ formatDuration(visit.duration) }}</span>
        </template>
        <DotIcon class="h-2.5 w-2.5 text-ink-gray-5" :radius="2" />
        <div class="flex items-center gap-1.5">
          <UserAvatar :user="visit.salesperson" size="xs" />
          {{ getUser(visit.salesperson).full_name }}
        </div>
        <template v-if="visit.location">
          <DotIcon class="h-2.5 w-2.5 text-ink-gray-5" :radius="2" />
          <span class="truncate">{{ visit.location }}</span>
        </template>
      </div>
      <div v-if="outcomeText" class="truncate text-ink-gray-7">
        {{ outcomeText }}
      </div>
      <div v-if="visit.next_step" class="truncate text-ink-gray-7">
        <span class="text-ink-gray-5">{{ __('Next step') }}:</span>
        {{ visit.next_step }}
      </div>
    </div>
    <div v-if="!readonly" class="flex items-start gap-1">
      <Dropdown
        :options="[
          {
            label: __('Delete'),
            icon: 'lucide-trash-2',
            onClick: () => {
              $dialog({
                title: __('Delete Visit'),
                message: __('Are you sure you want to delete this visit?'),
                actions: [
                  {
                    label: __('Delete'),
                    theme: 'red',
                    variant: 'solid',
                    onClick({ close }) {
                      modalRef.deleteVisit(visit.name)
                      close()
                    },
                  },
                ],
              })
            },
          },
        ]"
      >
        <Button
          icon="lucide-more-horizontal"
          variant="ghost"
          class="text-ink-gray-9 hover:bg-surface-gray-4"
          @click.stop.prevent
        />
      </Dropdown>
    </div>
  </div>
</template>
<script setup>
import CalendarIcon from '@/components/Icons/CalendarIcon.vue'
import DotIcon from '@/components/Icons/DotIcon.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { formatDate, formatDuration } from '@/utils'
import { usersStore } from '@/stores/users'
import { globalStore } from '@/stores/global'
import { Badge, Dropdown, Tooltip } from 'frappe-ui'
import { computed } from 'vue'

const props = defineProps({
  visit: { type: Object, required: true },
  modalRef: { type: Object, default: () => ({}) },
  readonly: { type: Boolean, default: false },
})

const { getUser } = usersStore()
const { $dialog } = globalStore()

const statusTheme = { Planned: 'blue', Done: 'green', Cancelled: 'gray' }

// the outcome is rich text; the card shows one plain line of it
const outcomeText = computed(() => {
  if (!props.visit.outcome) return ''
  const el = document.createElement('div')
  el.innerHTML = props.visit.outcome
  return (el.textContent || '').trim()
})
</script>
