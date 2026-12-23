namespace domain.ModelDto
{
    public class CartProductDto
    {
        public int ProductId { get; set; }
        public string ProductName { get; set; }
        public float SellingPrice { get; set; }
        public string ProductImageUrl { get; set; }
        public string Category { get; set; }
        public int Quantity { get; set; }
    }
}
