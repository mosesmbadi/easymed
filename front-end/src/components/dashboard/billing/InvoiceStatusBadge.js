import React from 'react';

// The server decides an invoice's status from its receipts; this only labels it.
export const INVOICE_STATUSES = {
  pending: { label: 'Unpaid', className: 'bg-yellow-100 text-yellow-800' },
  partial: { label: 'Partially Paid', className: 'bg-blue-100 text-blue-800' },
  paid: { label: 'Paid', className: 'bg-green-100 text-green-800' },
};

const InvoiceStatusBadge = ({ status }) => {
  const shown = INVOICE_STATUSES[status] || INVOICE_STATUSES.pending;
  return (
    <span className={`px-2 py-1 rounded-full text-xs font-medium ${shown.className}`}>
      {shown.label}
    </span>
  );
};

export default InvoiceStatusBadge;
