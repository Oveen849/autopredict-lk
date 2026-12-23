import Hero from '../components/home/Hero'
import HowItWorks from '../components/home/HowItWorks'
import PopularVehicles from '../components/home/PopularVehicles'
import Stats from '../components/home/Stats'

export default function Home() {
  return (
    <>
      <Hero />
      <Stats />
      <PopularVehicles />
      <HowItWorks />
    </>
  )
}