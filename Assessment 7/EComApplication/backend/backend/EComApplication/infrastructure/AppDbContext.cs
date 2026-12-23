using core.Interface;
using domain.Model;
using domain.Model.Cards;
using domain.Model.Cart;
using domain.Model.CountryState;
using domain.Model.Otp;
using domain.Model.Products;
using domain.Model.Sales;
using domain.Model.Users;
using Microsoft.EntityFrameworkCore;
using System;
using System.Collections.Generic;
using System.Data;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace infrastructure
{
    public class AppDbContext : DbContext, IAppDbContext
    {
        public AppDbContext(DbContextOptions<AppDbContext> options) : base(options)
        {

        }

        public DbSet<User> Users { get; set; }
        public DbSet<Otp> Otp { get; set; }
        public DbSet<UserType> UserTypes { get; set; }
        public DbSet<Country> Countries { get; set; }
        public DbSet<State> States { get; set; }
        public DbSet<Product> Products { get; set; }
        public DbSet<CartMaster> CartMasters { get; set; }
        public DbSet<CartDetail> CartDetails { get; set; }
        public DbSet<SalesMaster> SalesMasters { get; set; }
        public DbSet<SalesDetail> SalesDetails { get; set; }
        public DbSet<Card> Cards { get; set; }


        public IDbConnection GetConnection()
        {
            return this.Database.GetDbConnection();
        }
    }
}
