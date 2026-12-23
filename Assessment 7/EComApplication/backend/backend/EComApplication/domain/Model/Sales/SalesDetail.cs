
using domain.Model.Products;
using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace domain.Model.Sales
{
    public class SalesDetail
    {
        [Key]
        public int Id { get; set; }
        [ForeignKey("SalesMaster")]
        public int InvoiceId { get; set; }
        public SalesMaster SalesMaster { get; set; }
        [ForeignKey("Product")]
        public int ProductId { get; set; }
        public Product Product { get; set; }
        public string ProductCode { get; set; }
        public int SaleQuantity { get; set; }
        public float SellingPrice { get; set; }
    }
}
