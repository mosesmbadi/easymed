import { useEffect } from "react"
import { useRouter } from 'next/router';

import { useAuth } from "@/assets/hooks/use-auth";

// There is no public landing page: "/" only routes people to where they belong.
export default function Home() {
  const router = useRouter();
  const auth = useAuth();

  useEffect(()=>{
    if(!auth){
      router.replace('/auth/login');
    }else{
      router.replace(auth.role === "patient" ? '/patient-overview' : '/dashboard');
    }
  }, [auth]);

  return null;
}
