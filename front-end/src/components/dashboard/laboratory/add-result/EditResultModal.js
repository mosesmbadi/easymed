import React, { useEffect, useState } from 'react'
import { Dialog, DialogContent, DialogTitle } from '@mui/material'
import { toast } from 'react-toastify'

import { useAuth } from '@/assets/hooks/use-auth'
import { editLabRequestPanelResult } from '@/redux/service/laboratory'

// Change an entered result. A reason is required; the result goes back for
// approval, so other users don't see the new value until it's approved again.
const EditResultModal = ({ open, setOpen, item, panelName, onEdited }) => {
    const auth = useAuth()
    const [result, setResult] = useState('')
    const [reason, setReason] = useState('')
    const [saving, setSaving] = useState(false)

    useEffect(() => {
        if (open) {
            setResult(item?.result ?? '')
            setReason('')
        }
    }, [open, item])

    const handleClose = () => {
        if (!saving) setOpen(false)
    }

    const trimmedResult = result.trim()
    const trimmedReason = reason.trim()
    const unchanged = trimmedResult === String(item?.result ?? '').trim()
    const canSave = trimmedResult && trimmedReason && !unchanged && !saving

    const handleSave = async (e) => {
        e.preventDefault()
        if (!canSave) return
        setSaving(true)
        try {
            const response = await editLabRequestPanelResult(
                item.id, { result: trimmedResult, reason: trimmedReason }, auth)
            toast.success('Result edited. Approve it again to release it.')
            onEdited?.(response)
            setOpen(false)
        } catch (error) {
            toast.error(typeof error === 'string' ? error : 'Failed to edit result')
        } finally {
            setSaving(false)
        }
    }

    return (
        <Dialog fullWidth maxWidth="sm" open={open} onClose={handleClose}>
            <DialogTitle>
                <span className='text-lg font-semibold'>{`Edit result: ${panelName || ''}`}</span>
            </DialogTitle>
            <DialogContent>
                <form onSubmit={handleSave} className='flex flex-col gap-4'>
                    <p className='text-sm text-primary'>
                        Current result: <span className='font-semibold'>{item?.result}</span>
                    </p>
                    <label className='flex flex-col gap-1 text-sm'>
                        New result
                        <input
                            className='border border-gray rounded-lg px-3 py-2 focus:outline-none'
                            value={result}
                            maxLength={45}
                            onChange={(e) => setResult(e.target.value)}
                            autoFocus
                        />
                    </label>
                    <label className='flex flex-col gap-1 text-sm'>
                        Reason for editing <span className='text-xs text-gray_dark'>(required)</span>
                        <textarea
                            className='border border-gray rounded-lg px-3 py-2 focus:outline-none'
                            rows={3}
                            value={reason}
                            onChange={(e) => setReason(e.target.value)}
                        />
                    </label>
                    <p className='text-xs text-gray_dark'>
                        The edited result will need to be approved again before other users can see it.
                    </p>
                    <div className='flex justify-end gap-2'>
                        <button
                            type='button'
                            onClick={handleClose}
                            disabled={saving}
                            className='border border-primary text-primary px-4 py-2 text-sm rounded-xl'
                        >
                            Cancel
                        </button>
                        <button
                            type='submit'
                            disabled={!canSave}
                            className='bg-primary text-white px-4 py-2 text-sm rounded-xl disabled:opacity-50'
                        >
                            {saving ? 'Saving...' : 'Save'}
                        </button>
                    </div>
                </form>
            </DialogContent>
        </Dialog>
    )
}

export default EditResultModal
