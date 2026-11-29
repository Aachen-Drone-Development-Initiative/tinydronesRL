# tinydronesRL

## First Goal

Stable hovering drone using RL.

## (big picture) Tasks

1. Understand Pufferlib and drone example environment
2. Figure out how to determine physical parameters of drone (Ixx, Iyy, ...)
3. Understand Betaflight: need motor controll, custom elrs packets
4. Understand ELRS: drone <-> PC communication, Python elrs driver, (cheaper RX as TX)

## Links

### Software

- [Pufferlib (RL library)](https://puffer.ai/)
- [Betaflight (Drone Firmware)](https://github.com/betaflight/betaflight)
- [ExpressLRS (Radio/Data Transmission)](https://www.expresslrs.org/)
- [OpenIPC (Video Transmission)](https://openipc.org/)

### Hardware

- [Meteor75 Pro II](https://betafpv.com/products/meteor75-pro-ii-o4-brushless-whoop-quadcopter?variant=44067834953862)
- [PI Zero 2W](https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/)

### Info Resources

- [tensaur/drone slides](./references/summit-26.pdf)

### Interesting Papers

- [AI-IO: An Aerodynamics-Inspired Real-Time Inertial Odometry for Quadrotors](https://csfalpha.github.io/AI-IO.github.io/)
- [Mathematical Modelling and Parameter Identification of Quadrotor (a survey)](https://www.researchgate.net/profile/Peter-Hubinsky-2/publication/270163654_Mathematical_Modelling_and_Parameter_Identification_of_Quadrotor_a_survey/links/54b6642e0cf2bd04be320660/Mathematical-Modelling-and-Parameter-Identification-of-Quadrotor-a-survey.pdf)
- [MonoRace: Winning Champion-Level Drone Racing with Robust Monocular AI](https://arxiv.org/pdf/2601.15222v1)
- [Champion-level drone racing using deep reinforcement learning](https://rpg.ifi.uzh.ch/docs/Nature23_Kaufmann.pdf)
