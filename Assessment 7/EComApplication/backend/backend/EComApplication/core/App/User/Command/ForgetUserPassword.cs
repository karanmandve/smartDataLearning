using core.Interface;
using MediatR;
using Microsoft.EntityFrameworkCore;
using PasswordGenerator;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace core.App.User.Command
{
    public class ForgetUserPassword : IRequest<bool>
    {
        public string Username { get; set; }
        public string Otp { get; set; }
    }

    public class ForgetUserPasswordHandler : IRequestHandler<ForgetUserPassword, bool>
    {
        private readonly IAppDbContext _context;
        private readonly IEmailService _emailService;

        public ForgetUserPasswordHandler(IAppDbContext context, IEmailService emailService)
        {
            _context = context;
            _emailService = emailService;
        }

        public async Task<bool> Handle(ForgetUserPassword request, CancellationToken cancellationToken)
        {
            var username = request.Username;
            var requestOtp = request.Otp;

            var existingUser = await _context.Set<domain.Model.Users.User>().FirstOrDefaultAsync(x => x.Username == username);

            var otp = await _context.Set<domain.Model.Otp.Otp>().FirstOrDefaultAsync(x => x.Username == username && x.Code == requestOtp && x.Expiration > DateTime.Now);

            if (existingUser == null || otp == null)
            {
                return false;
            }

            // Generate new password
            var passwordGenerator = new Password(true, true, true, true, 13);
            string password = passwordGenerator.Next();
            password = password.Replace("\\", "");
            password = $"{password}#";

            existingUser.Password = BCrypt.Net.BCrypt.HashPassword(password);

            await _context.SaveChangesAsync();

            await _emailService.SendEmailAsync(
                existingUser.Email,
                "Password Reset",
                $"<html><body style='font-family: Arial, sans-serif;'>" +
                $"<table width='100%' cellpadding='0' cellspacing='0' style='background-color: #f4f4f4; padding: 20px;'>" +
                $"  <tr>" +
                $"    <td align='center' style='background-color: #2E3B4E; padding: 20px; color: white; font-size: 24px; font-weight: bold;'>" +
                $"      <h1 style='margin: 0; color: white;'>Password Reset</h1>" +
                $"    </td>" +
                $"  </tr>" +
                $"  <tr>" +
                $"    <td style='background-color: white; padding: 40px; border-radius: 8px; box-shadow: 0px 4px 8px rgba(0, 0, 0, 0.1);'>" +
                $"      <p style='font-size: 18px;'>Dear {existingUser.FirstName},</p>" +
                $"      <p style='font-size: 16px;'>You requested a password reset for your account on <strong>EComApplication</strong>.</p>" +
                $"      <p style='font-size: 16px;'><strong>Your new password is:</strong> {password}</p>" +
                $"      <p style='font-size: 16px;'>Please ensure to keep your credentials secure. If you did not request this reset, please contact our support team immediately.</p>" +
                $"      <p style='font-size: 16px;'>Thank you for using <strong>EComApplication</strong>.</p>" +
                $"      <p style='font-size: 16px;'>Best regards,<br>The EComApplication Team</p>" +
                $"    </td>" +
                $"  </tr>" +
                $"  <tr>" +
                $"    <td align='center' style='background-color: #2E3B4E; padding: 20px; color: white; font-size: 14px;'>" +
                $"      <p>© {DateTime.Now.Year} EComApplication. All rights reserved.</p>" +
                $"    </td>" +
                $"  </tr>" +
                $"</table>" +
                $"</body></html>"
            );


            return true;
        }
    }
}
