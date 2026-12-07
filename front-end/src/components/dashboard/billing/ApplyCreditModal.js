import React, { useEffect, useState } from 'react';
import {
  Dialog, DialogTitle, DialogContent, DialogActions, Button, Checkbox,
  Table, TableHead, TableRow, TableCell, TableBody, Typography, CircularProgress,
} from '@mui/material';
import { toast } from 'react-toastify';
import { useAuth } from '@/assets/hooks/use-auth';
import { applyReceiptCredit, fetchInsuranceInvoices, fetchPatientInvoices } from '@/redux/service/billing';
import { formatMoney } from '@/functions/money';

// What this payer still owes on a row: the insurer's list carries
// insurance_balance, the patient's list patient_balance.
const owedOn = (invoice) =>
  parseFloat(invoice.insurance_balance ?? invoice.patient_balance ?? 0) || 0;

/**
 * Puts a receipt's unallocated credit on the payer's unpaid invoices, oldest
 * line first, as a payment at the till would.
 */
const ApplyCreditModal = ({ receipt, onClose, onApplied }) => {
  const auth = useAuth();
  const [invoices, setInvoices] = useState([]);
  const [selected, setSelected] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!auth || !receipt) return;
    const load = receipt.insurance
      ? fetchInsuranceInvoices(auth, receipt.insurance, 'pending')
      : fetchPatientInvoices(auth, receipt.patient, 'pending');
    load
      .then((rows) => setInvoices((Array.isArray(rows) ? rows : rows?.results || []).filter((inv) => owedOn(inv) > 0)))
      .catch(() => toast.error('Could not load the unpaid invoices'))
      .finally(() => setLoading(false));
  }, [auth, receipt]);

  const toggle = (id) =>
    setSelected((current) => (current.includes(id) ? current.filter((x) => x !== id) : [...current, id]));

  const handleApply = async () => {
    setSaving(true);
    try {
      const updated = await applyReceiptCredit(auth, receipt.id, selected);
      const left = parseFloat(updated?.unallocated_amount || 0);
      toast.success(left > 0
        ? `Credit applied. ${formatMoney(left)} is still held on account.`
        : 'Credit applied in full.');
      onApplied();
    } catch (err) {
      toast.error(err?.message || 'Could not apply the credit');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>
        Apply credit from receipt #{receipt.id}
      </DialogTitle>
      <DialogContent>
        <Typography variant="body2" sx={{ mb: 2 }}>
          {receipt.patient_name || receipt.insurance_name} has{' '}
          <strong>{formatMoney(receipt.unallocated_amount)}</strong> on account. Choose the invoices to put it on.
        </Typography>
        {loading ? (
          <CircularProgress size={24} />
        ) : invoices.length === 0 ? (
          <Typography variant="body2" color="text.secondary">
            This customer has no unpaid invoices. Keep the credit on account, or refund it.
          </Typography>
        ) : (
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell padding="checkbox" />
                <TableCell>Invoice</TableCell>
                <TableCell>Date</TableCell>
                <TableCell align="right">Still owed</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {invoices.map((inv) => (
                <TableRow key={inv.id} hover onClick={() => toggle(inv.id)} sx={{ cursor: 'pointer' }}>
                  <TableCell padding="checkbox">
                    <Checkbox checked={selected.includes(inv.id)} />
                  </TableCell>
                  <TableCell>{inv.invoice_number}</TableCell>
                  <TableCell>{inv.invoice_date}</TableCell>
                  <TableCell align="right">{formatMoney(owedOn(inv))}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={saving}>Cancel</Button>
        <Button variant="contained" onClick={handleApply} disabled={saving || selected.length === 0}>
          {saving ? 'Applying...' : 'Apply credit'}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default ApplyCreditModal;
