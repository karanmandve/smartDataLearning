
using System;
using System.ComponentModel.DataAnnotations;

namespace domain.Model.Products
{
    public class Product
    {
        [Key]
        public int Id { get; set; }
        public string ProductName { get; set; }
        public string ProductCode { get; set; }
        public string ProductImageUrl { get; set; }
        public int UserId { get; set; }
        public string Category { get; set; }
        public string Brand { get; set; }
        public float SellingPrice { get; set; }
        public float PurchasePrice { get; set; }
        public DateTime PurchaseDate { get; set; }
        public int Stock { get; set; }
        public bool IsDeleted { get; set; }
    }
}
