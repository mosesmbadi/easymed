import React, { useContext, useState } from "react";
import * as Yup from "yup";
import { Formik, Field, Form, ErrorMessage } from "formik";
import { authContext } from "@/components/use-context";
import { useRouter } from "next/router";
import Link from "next/link";
import { GoEye, GoEyeClosed } from "react-icons/go";
import InteropIllustration from "@/components/auth/InteropIllustration";

const Login = () => {
  const [password, setPassword]= useState("password")
  const [loading, setLoading] = useState(false);
  const { loginUser, user } = useContext(authContext);
  console.log("USER_AUTH ",user);
  const router = useRouter();

  const passwordVisibilityToggle = () => {
    if(password === "password"){
      setPassword("text")
    }else{
      setPassword("password")
    }
  }

  const initialValues = {
    email: "",
    password: "",
  };

  const validationSchema = Yup.object().shape({
    email: Yup.string()
      .email("This is not a valid email")
      .required("Email is required!"),
    password: Yup.string()
      // .test(
      //   "len",
      //   "The password must be between 6 and 20 characters.",
      //   (val) =>
      //     !val || (val.toString().length >= 6 && val.toString().length <= 40)
      // )
      .required("Password is required!"),
  });

  const handleLogin = async (formValue, helpers) => {
    try {
      setLoading(true);
      await loginUser(formValue.email, formValue.password).then((res) => {
        console.log("LOGIN_RESPONSE ",res)
        helpers.resetForm();
        setLoading(false);
        // if(user?.role === 'patient'){
        //   router.push("/")
        // }else{
        //   router.push('/dashboard')
        // }
      });
    } catch (err) {
      setLoading(false);
      console.log("LOGIN_ERROR ", err);
    }
  };

  return (
    <section className="flex min-h-screen bg-white">
      {/* Illustration: hidden on small screens, where the form gets the whole width */}
      <div className="hidden lg:flex lg:w-[60%] bg-background items-center justify-center p-8">
        <InteropIllustration className="w-full max-w-[760px] h-auto max-h-[92vh]" />
      </div>

      <div className="w-full lg:w-[40%] flex items-center justify-center px-6 py-10">
        <div className="w-full max-w-sm space-y-6">
          <div className="space-y-4">
            <img src="/images/easymed-logo.png" alt="EaSyMed" className="h-16 w-auto" />
            <div>
              <h1 className="text-2xl font-semibold text-primary">Welcome to EasyMed 👋</h1>
              <p className="text-sm text-gray_dark mt-1">
                Sign in to pick up where your team left off.
              </p>
            </div>
          </div>

          <Formik
            initialValues={initialValues}
            validationSchema={validationSchema}
            onSubmit={handleLogin}
          >
            <Form className="space-y-4">
              <div>
                <label htmlFor="email" className="block text-xs font-medium text-primary mb-1">
                  Email
                </label>
                <Field
                  id="email"
                  className="block w-full border border-gray rounded-lg text-sm py-2.5 px-3 focus:outline-none focus:border-primary_light"
                  type="email"
                  placeholder="you@hospital.com"
                  name="email"
                  autoComplete="email"
                />
                <ErrorMessage name="email" component="div" className="text-warning text-xs mt-1" />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label htmlFor="password" className="block text-xs font-medium text-primary">
                    Password
                  </label>
                  <Link href="/auth/forgot-password" className="text-xs text-primary_light hover:underline">
                    Forgot password?
                  </Link>
                </div>
                <div className="flex items-center border border-gray rounded-lg pr-3 focus-within:border-primary_light">
                  <Field
                    id="password"
                    className="block w-full text-sm py-2.5 px-3 rounded-lg focus:outline-none"
                    type={password}
                    placeholder="············"
                    name="password"
                    autoComplete="current-password"
                  />
                  <button
                    type="button"
                    onClick={passwordVisibilityToggle}
                    className="text-gray_dark hover:text-primary"
                    aria-label={password === "password" ? "Show password" : "Hide password"}
                  >
                    {password === "password" ? <GoEye /> : <GoEyeClosed />}
                  </button>
                </div>
                <ErrorMessage name="password" component="div" className="text-warning text-xs mt-1" />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="bg-primary hover:opacity-90 disabled:opacity-70 w-full rounded-lg text-sm py-3 text-white flex items-center justify-center"
              >
                {loading && (
                  <svg
                    aria-hidden="true"
                    role="status"
                    className="inline mr-2 w-4 h-4 animate-spin"
                    viewBox="0 0 100 101"
                    fill="none"
                    xmlns="http://www.w3.org/2000/svg"
                  >
                    <path
                      d="M100 50.5908C100 78.2051 77.6142 100.591 50 100.591C22.3858 100.591 0 78.2051 0 50.5908C0 22.9766 22.3858 0.59082 50 0.59082C77.6142 0.59082 100 22.9766 100 50.5908ZM9.08144 50.5908C9.08144 73.1895 27.4013 91.5094 50 91.5094C72.5987 91.5094 90.9186 73.1895 90.9186 50.5908C90.9186 27.9921 72.5987 9.67226 50 9.67226C27.4013 9.67226 9.08144 27.9921 9.08144 50.5908Z"
                      fill="#43a3c7"
                    ></path>
                    <path
                      d="M93.9676 39.0409C96.393 38.4038 97.8624 35.9116 97.0079 33.5539C95.2932 28.8227 92.871 24.3692 89.8167 20.348C85.8452 15.1192 80.8826 10.7238 75.2124 7.41289C69.5422 4.10194 63.2754 1.94025 56.7698 1.05124C51.7666 0.367541 46.6976 0.446843 41.7345 1.27873C39.2613 1.69328 37.813 4.19778 38.4501 6.62326C39.0873 9.04874 41.5694 10.4717 44.0505 10.1071C47.8511 9.54855 51.7191 9.52689 55.5402 10.0491C60.8642 10.7766 65.9928 12.5457 70.6331 15.2552C75.2735 17.9648 79.3347 21.5619 82.5849 25.841C84.9175 28.9121 86.7997 32.2913 88.1811 35.8758C89.083 38.2158 91.5421 39.6781 93.9676 39.0409Z"
                      fill="#ffffff"
                    ></path>
                  </svg>
                )}
                {loading ? "Signing in..." : "Sign in"}
              </button>
            </Form>
          </Formik>

          <p className="text-sm text-center text-gray_dark">
            New on our platform?{" "}
            <Link href="/auth/register" className="text-primary_light hover:underline">
              Create an account
            </Link>
          </p>

          <div className="flex items-center gap-3">
            <span className="h-px flex-1 bg-gray_dark_light" />
            <span className="text-xs text-gray_dark">staff accounts</span>
            <span className="h-px flex-1 bg-gray_dark_light" />
          </div>
          <p className="text-xs text-center text-gray_dark">
            Staff accounts are set up by your system administrator. If you can&apos;t sign in,
            ask them to reset your password.
          </p>
        </div>
      </div>
    </section>
  );
};

export default Login;
