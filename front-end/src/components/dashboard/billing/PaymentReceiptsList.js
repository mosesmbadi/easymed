import React, { useEffect, useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  CircularProgress,
  Chip,
  FormControlLabel,
  Switch,
} from '@mui/material';
import {
  DataGrid,
  Column,
  Paging,
  FilterRow,
  HeaderFilter,
  SearchPanel,
  Sorting,
} from 'devextreme-react/data-grid';
import { Print as PrintIcon, Refresh as RefreshIcon } from '@mui/icons-material';
import { useAuth } from '@/assets/hooks/use-auth';
import { fetchPaymentReceipts } from '@/redux/service/billing';
import { toast } from 'react-toastify';
import { formatMoney } from '@/functions/money';
import ApplyCreditModal from './ApplyCreditModal';

const PaymentReceiptsList = () => {
  const auth = useAuth();
  const [receipts, setReceipts] = useState([]);
  const [loading, setLoading] = useState(false);
  // Receipts holding money that is on no invoice yet: the customers' credit.
  const [creditOnly, setCreditOnly] = useState(false);
  const [applying, setApplying] = useState(null);

  const loadReceipts = async () => {
    if (!auth) return;
    
    setLoading(true);
    try {
      const data = await fetchPaymentReceipts(auth, creditOnly ? { unallocated: 'true' } : {});
      setReceipts(data);
    } catch (error) {
      toast.error('Failed to load payment receipts');
      console.error('Error loading receipts:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReceipts();
  }, [auth, creditOnly]);

  const totalCredit = receipts.reduce((sum, r) => sum + (parseFloat(r.unallocated_amount) || 0), 0);

  const handlePrintReceipt = async (receiptId) => {
    try {
      const resp = await fetch(`/api/billing/payment-receipt?id=${receiptId}`, {
        headers: {
          'Authorization': `Bearer ${auth?.token}`,
        }
      });
      
      if (!resp.ok) {
        const txt = await resp.text();
        toast.error(txt || 'Failed to download receipt');
      } else {
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        window.open(url, '_blank');
        setTimeout(() => URL.revokeObjectURL(url), 60000);
      }
    } catch (error) {
      toast.error('Error downloading receipt');
      console.error('Error:', error);
    }
  };

  const renderPrintButton = (cellData) => {
    const hasCredit = parseFloat(cellData.data.unallocated_amount) > 0;
    return (
      <Box display="flex" gap={1} justifyContent="center">
        <Button
          variant="outlined"
          size="small"
          startIcon={<PrintIcon />}
          onClick={() => handlePrintReceipt(cellData.data.id)}
          sx={{ textTransform: 'none' }}
        >
          Print
        </Button>
        {hasCredit && (
          <Button
            variant="contained"
            size="small"
            onClick={() => setApplying(cellData.data)}
            sx={{ textTransform: 'none' }}
          >
            Apply credit
          </Button>
        )}
      </Box>
    );
  };

  const renderUnallocated = (cellData) => {
    const value = parseFloat(cellData.value) || 0;
    return value > 0
      ? <span style={{ color: '#b45309', fontWeight: 600 }}>{formatMoney(value)}</span>
      : formatMoney(0);
  };

  const renderCustomerName = (cellData) => {
    const { patient_name, insurance_name } = cellData.data;
    return (
      <Box>
        <Typography variant="body2">
          {patient_name || insurance_name || 'N/A'}
        </Typography>
        <Chip
          label={patient_name ? 'Cash' : 'Credit'}
          size="small"
          color={patient_name ? 'success' : 'primary'}
          sx={{ mt: 0.5, height: '20px', fontSize: '0.7rem' }}
        />
      </Box>
    );
  };

  const renderAmount = (cellData) => {
    return formatMoney(cellData.value || 0);
  };

  const getPaidInvoicesFromReceipt = (receipt) => {
    if (!receipt) return [];

    if (Array.isArray(receipt.invoice_numbers) && receipt.invoice_numbers.length > 0) {
      return receipt.invoice_numbers.filter(Boolean);
    }

    if (Array.isArray(receipt.allocations) && receipt.allocations.length > 0) {
      const fromAllocations = receipt.allocations
        .map((alloc) => alloc?.invoice_number)
        .filter(Boolean);
      return Array.from(new Set(fromAllocations));
    }

    return [];
  };

  const renderLinkedInvoices = (cellData) => {
    const invoices = getPaidInvoicesFromReceipt(cellData.data);
    if (!invoices.length) return 'N/A';
    return invoices.join(', ');
  };

  const renderDate = (cellData) => {
    const date = cellData.value ? new Date(cellData.value) : null;
    return date ? date.toLocaleDateString('en-GB') : 'N/A';
  };

  return (
    <Card sx={{ mt: 3 }}>
      <CardContent>
        <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
          <Typography variant="h6" component="h2">
            Payment Receipts
          </Typography>
          <Box display="flex" alignItems="center" gap={2}>
          <FormControlLabel
            control={<Switch checked={creditOnly} onChange={(e) => setCreditOnly(e.target.checked)} />}
            label={creditOnly
              ? `Unallocated credit only (${formatMoney(totalCredit)})`
              : 'Unallocated credit only'}
          />
          <Button
            variant="outlined"
            size="small"
            startIcon={loading ? <CircularProgress size={16} /> : <RefreshIcon />}
            onClick={loadReceipts}
            disabled={loading}
            sx={{ textTransform: 'none' }}
          >
            Refresh
          </Button>
          </Box>
        </Box>

        <DataGrid
          dataSource={receipts}
          showBorders={true}
          rowAlternationEnabled={true}
          columnAutoWidth={true}
          wordWrapEnabled={true}
          height={500}
        >
          <FilterRow visible={true} />
          <HeaderFilter visible={true} />
          <SearchPanel visible={true} placeholder="Search receipts..." />
          <Paging defaultPageSize={10} />
          <Sorting mode="multiple" />

          <Column
            dataField="id"
            caption="Receipt #"
            width={100}
            alignment="center"
          />
          
          <Column
            caption="Customer"
            cellRender={renderCustomerName}
            width={180}
          />

          <Column
            dataField="payment_mode_name"
            caption="Payment Mode"
            width={150}
          />

          <Column
            dataField="invoice_numbers"
            caption="Paid Invoice(s)"
            width={260}
            cellRender={renderLinkedInvoices}
            allowHeaderFiltering={false}
          />

          <Column
            dataField="total_amount"
            caption="Amount"
            cellRender={renderAmount}
            width={130}
            alignment="right"
          />

          <Column
            dataField="unallocated_amount"
            caption="Unallocated"
            cellRender={renderUnallocated}
            width={130}
            alignment="right"
          />

          <Column
            dataField="reference_number"
            caption="Reference"
            width={150}
          />

          <Column
            dataField="payment_date"
            caption="Payment Date"
            cellRender={renderDate}
            width={120}
            dataType="date"
          />

          <Column
            caption="Actions"
            cellRender={renderPrintButton}
            width={230}
            alignment="center"
            allowFiltering={false}
            allowSorting={false}
          />
        </DataGrid>
        {applying && (
          <ApplyCreditModal
            receipt={applying}
            onClose={() => setApplying(null)}
            onApplied={() => { setApplying(null); loadReceipts(); }}
          />
        )}
      </CardContent>
    </Card>
  );
};

export default PaymentReceiptsList;
