using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace domain.ModelDto
{
    public class CheckoutDto
    {
        public int UserId { get; set; }
        public string DeliveryAddress { get; set; }
        public int DeliveryZipcode { get; set; }
        public int DeliveryStateId { get; set; }
        public int DeliveryCountryId { get; set; }
    }
}
