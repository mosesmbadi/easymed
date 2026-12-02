import React from 'react'

// Marks a result that was changed through Edit. On screen only: the printed
// report doesn't carry it.
const EditedBadge = ({ item }) => {
  const edit = item.last_edit
  const title = edit
    ? `Edited${edit.edited_by ? ` by ${edit.edited_by}` : ''}${edit.edited_on ? ` on ${new Date(edit.edited_on).toLocaleString()}` : ''}. Was: ${edit.previous_result ?? '-'}. Reason: ${edit.reason}`
    : 'Edited result'
  return (
    <sup title={title} className='ml-1 px-1 rounded bg-orange text-white text-[10px] font-bold cursor-help'>E</sup>
  )
}

export default EditedBadge
