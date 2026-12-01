<template>
  <LayoutHeader>
    <template #left-header>
      <ViewBreadcrumbs v-model="viewControls" routeName="Visits" />
    </template>
    <template #right-header>
      <CustomActions
        v-if="visitsListView?.customListActions"
        :actions="visitsListView.customListActions"
      />
      <Button
        variant="solid"
        :label="__('Create')"
        iconLeft="lucide-plus"
        @click="showVisit()"
      />
    </template>
  </LayoutHeader>
  <ViewControls
    ref="viewControls"
    v-model="visits"
    v-model:loadMore="loadMore"
    v-model:resizeColumn="triggerResize"
    v-model:updatedPageCount="updatedPageCount"
    doctype="CRM Visit"
    :options="{
      allowedViews: ['list', 'group_by'],
    }"
  />
  <VisitsListView
    v-if="visits.data && rows.length"
    ref="visitsListView"
    v-model="visits.data.page_length_count"
    v-model:list="visits"
    :rows="rows"
    :columns="columns"
    :options="{
      showTooltip: false,
      resizeColumn: true,
      rowCount: visits.data.row_count,
      totalCount: visits.data.total_count,
    }"
    @showVisit="showVisit"
    @loadMore="() => loadMore++"
    @columnWidthUpdated="() => triggerResize++"
    @updatePageCount="(count) => (updatedPageCount = count)"
    @applyFilter="(data) => viewControls.applyFilter(data)"
    @applyLikeFilter="(data) => viewControls.applyLikeFilter(data)"
    @likeDoc="(data) => viewControls.likeDoc(data)"
    @selectionsChanged="
      (selections) => viewControls.updateSelections(selections)
    "
  />
  <EmptyState
    v-else-if="visits.data && !rows.length"
    name="Visits"
    :icon="VisitIcon"
    :title="__('No visits yet')"
    :description="
      __(
        'Customer visits and meetings planned or recorded on leads, deals and organizations appear here.',
      )
    "
    :filtered="!!Object.keys(visits.params?.filters || {}).length"
    @create="showVisit()"
  />
</template>

<script setup>
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import CustomActions from '@/components/CustomActions.vue'
import VisitIcon from '@/components/Icons/VisitIcon.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewControls from '@/components/ViewControls.vue'
import VisitsListView from '@/components/ListViews/VisitsListView.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import { useDoctypeModal } from '@/composables/doctypeModal'
import { timestampCell } from '@/composables/useTimelinePreferences'
import { usersStore } from '@/stores/users'
import { formatDate, nowDatetime } from '@/utils'
import { computed, ref } from 'vue'

const { getUser } = usersStore()
const { showModal } = useDoctypeModal()

const visitsListView = ref(null)

// visits data is loaded in the ViewControls component
const visits = ref({})
const loadMore = ref(1)
const triggerResize = ref(1)
const updatedPageCount = ref(20)
const viewControls = ref(null)

const rows = computed(() => {
  if (
    !visits.value?.data?.data ||
    !['list', 'group_by'].includes(visits.value.data.view_type)
  )
    return []
  return visits.value.data.data.map((visit) => {
    let _rows = {}
    visits.value.data.rows.forEach((row) => {
      _rows[row] = visit[row]
      if (row === 'start') {
        _rows[row] = formatDate(visit.start, 'D MMM YYYY, hh:mm a')
      } else if (row === 'salesperson') {
        _rows[row] = {
          label: visit.salesperson && getUser(visit.salesperson).full_name,
          ...(visit.salesperson && getUser(visit.salesperson)),
        }
      } else if (row === 'organization') {
        _rows[row] = { label: visit.organization }
      } else if (row === 'status') {
        _rows[row] = { label: visit.status, color: statusTheme[visit.status] }
      } else if (['modified', 'creation'].includes(row)) {
        _rows[row] = timestampCell(visit[row])
      }
    })
    return _rows
  })
})

const statusTheme = { Planned: 'blue', Done: 'green', Cancelled: 'gray' }

const columns = computed(() => {
  let _columns = visits.value?.data?.columns || []

  // Set align right for last column
  if (_columns.length) {
    _columns = _columns.map((col, index) => {
      if (index === _columns.length - 1) {
        return { ...col, align: 'right' }
      }
      return col
    })
  }

  return _columns
})

function showVisit(name) {
  showModal({
    name: typeof name === 'string' ? name : null,
    doctype: 'CRM Visit',
    title: 'Visit',
    // the dialog applies defaults when editing too, so only a new visit gets them
    defaults:
      typeof name === 'string'
        ? {}
        : {
            visit_type: 'Visit',
            status: 'Planned',
            salesperson: getUser().name,
            start: nowDatetime(),
          },
    callbacks: {
      afterInsert: () => visits.value.reload(),
      afterUpdate: () => visits.value.reload(),
    },
  })
}
</script>
