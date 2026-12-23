using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace domain.ModelDto
{
    public class CheckoutResponseDto
    {
        public bool Success { get; set; }
        public string Message { get; set; }
        public string InvoiceId { get; set; }
        public string InvoiceUrl { get; set; }

    }
}
