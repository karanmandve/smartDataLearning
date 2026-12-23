using core.App.Cart.Command;
using core.App.Product.Command;
using core.App.Product.Query;
using core.App.User.Query;
using domain.ModelDto;
using MediatR;
using Microsoft.AspNetCore.Mvc;

namespace EComApplication.Controllers
{
    [Route("api/[controller]")]
    [ApiController]
    public class ProductController : ControllerBase
    {
        private readonly IMediator _mediator;
        public ProductController(IMediator mediator)
        {
            _mediator = mediator;
        }

        [HttpPost("add-product")]
        public async Task<IActionResult> AddProduct(ProductDto model)
        {
            if (model.ImageFile == null)
            {
                return BadRequest(new
                {
                    statusCode = 400,
                    message = "Image is required"
                });
            }

            using (var stream = model.ImageFile.OpenReadStream())
            {
                var command = new AddProductCommand
                {
                    FileStream = stream,
                    FileName = model.ImageFile.FileName,
                    Product = model
                };

                var result = await _mediator.Send(command);
                if (!result)
                {
                    return Conflict(new
                    {
                        statusCode = 409,
                        message = "Product already exist"
                    });
                }
                return Ok(new
                {
                    statusCode = 200,
                    message = "Product Created Successfully"
                });
            }

        }


        [HttpDelete("delete-product/{id}")]
        public async Task<IActionResult> DeleteProduct(int id)
        {

            var result = await _mediator.Send(new DeleteProductCommand { ProductId = id });
            if (!result)
            {
                return NotFound(new
                {
                    statusCode = 404,
                    message = "Product not found"
                });
            }
            return Ok(new
            {
                statusCode = 200,
                message = "Product Deleted Successfully"
            });
        }

        [HttpPut("update-product")]
        public async Task<IActionResult> UpdateProduct(domain.ModelDto.ProductDto product)
        {

            if (product.ImageFile == null)
            {
                var command = new UpdateProductCommand
                {
                    FileStream = null,
                    FileName = null,
                    Product = product
                };

                var result = await _mediator.Send(command);
                if (!result)
                {
                    return NotFound(new
                    {
                        statusCode = 404,
                        message = "Product Not Found"
                    });
                }
                return Ok(new
                {
                    statusCode = 200,
                    message = "Product Updated Successfully"
                });

            }

            using (var stream = product.ImageFile.OpenReadStream())
            {
                var command = new UpdateProductCommand
                {
                    FileStream = stream,
                    FileName = product.ImageFile.FileName,
                    Product = product
                };

                var result = await _mediator.Send(command);
                if (!result)
                {
                    return NotFound(new
                    {
                        statusCode = 404,
                        message = "Product Not Found"
                    });
                }
                return Ok(new
                {
                    statusCode = 200,
                    message = "Product Updated Successfully"
                });
            }
        }


        [HttpGet("get-product-by-user-id/{userId}")]
        public async Task<IActionResult> GetProductByUserId(int userId)
        {
            var result = await _mediator.Send(new GetAllProductByUserIdQuery { UserId = userId });

            if (result == null)
            {
                return NotFound(new
                {
                    statusCode = 404,
                    message = "Product not found"
                });
            }

            return Ok(result);
        }

        [HttpGet("get-all-product")]
        public async Task<IActionResult> GetAllProduct()
        {
            var result = await _mediator.Send(new GetAllProductQuery { });

            if (result == null)
            {
                return NotFound(new
                {
                    statusCode = 404,
                    message = "Product not found"
                });
            }

            return Ok(result);
        }







    }
}
