import { IsEmail, IsString, Matches, MaxLength } from 'class-validator'
import { Transform } from 'class-transformer'

export class VerificationCodeDto {
  @Transform(({ value }) => (typeof value === 'string' ? value.trim() : value))
  @IsEmail()
  @MaxLength(254)
  email!: string
}

export class RegisterDto extends VerificationCodeDto {
  @IsString()
  @Matches(/^(?=.*[A-Za-z])(?=.*\d).{8,128}$/)
  password!: string

  @Matches(/^\d{6}$/)
  verificationCode!: string
}

export class LoginDto extends VerificationCodeDto {
  @IsString()
  password!: string
}
