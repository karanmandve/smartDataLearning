using domain.Model.CountryState;
using domain.Model.Users;
using Microsoft.AspNetCore.Http;
using System;
using System.Collections.Generic;
using System.ComponentModel.DataAnnotations.Schema;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace domain.ModelDto
{
    public class RegisterDto
    {
        public string FirstName { get; set; }
        public string LastName { get; set; }
        public string Email { get; set; }
        public string Mobile { get; set; }
        public DateOnly DOB { get; set; }
        public int UserTypeId { get; set; }
        public IFormFile File { get; set; }
        public string Address { get; set; }
        public int Zipcode { get; set; }
        public int StateId { get; set; }
        public int CountryId { get; set; }


    }
}
